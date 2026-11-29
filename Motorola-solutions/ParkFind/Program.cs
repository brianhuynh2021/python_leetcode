using System.Security.Cryptography;
using System.Text.Json;
using Confluent.Kafka;
using Npgsql;
using QRCoder;
using StackExchange.Redis;

if (args.Contains("--gateway")) { await GatewayApp.Run(args); return; }

var builder = WebApplication.CreateBuilder(args);
var config = new Settings(
    Environment.GetEnvironmentVariable("DATABASE_URL") ?? "Host=localhost;Port=5432;Database=parkfind;Username=parkfind;Password=parkfind",
    Environment.GetEnvironmentVariable("KAFKA_BOOTSTRAP") ?? "localhost:9092",
    Environment.GetEnvironmentVariable("REDIS_URL") ?? "localhost:6379");
builder.Services.AddSingleton(config);
builder.Services.AddSingleton<Database>();
builder.Services.AddSingleton<TicketCache>();
builder.Services.AddSingleton<Producer>();
builder.Services.AddSingleton<HomeSecurity>();
builder.Services.AddHttpClient("gateway", client => { client.BaseAddress = new Uri(Environment.GetEnvironmentVariable("GATEWAY_URL") ?? "http://localhost:8081"); client.Timeout = TimeSpan.FromSeconds(8); });
if (args.Contains("--worker")) { builder.Services.AddHostedService<EventWorker>(); builder.Services.AddHostedService<HomeWorker>(); }
var app = builder.Build();
await app.Services.GetRequiredService<Database>().Initialize();
await app.Services.GetRequiredService<HomeSecurity>().Initialize();
if (!args.Contains("--worker")) {
 app.UseDefaultFiles(); app.UseStaticFiles();
 app.MapHomeSecurity();
 app.MapGatewayProxy();
 app.MapGet("/api/health", async (Database db) => { try { await using var c = await db.Open(); return Results.Ok(new { status = "ok", database = "connected" }); } catch { return Results.StatusCode(503); } });
 app.MapGet("/api/parking", async (Database db) => Results.Ok(await db.Snapshot()));
 app.MapGet("/api/tickets/{code}", async (string code, Database db, TicketCache cache) => {
   var normalized = code.Trim().ToUpperInvariant(); var ticket = await cache.Get(normalized) ?? await db.FindTicket(normalized);
   if (ticket is null) return Results.NotFound(new { message = "Không tìm thấy vé đang hoạt động. Hãy kiểm tra lại mã vé." });
   await cache.Put(ticket); return Results.Ok(ticket);
 });
 app.MapGet("/api/tickets/{code}/qr", async (string code, HttpRequest request, Database db) => {
   if (await db.FindTicket(code.Trim().ToUpperInvariant()) is null) return Results.NotFound();
   var url = $"{request.Scheme}://{request.Host}/?ticket={Uri.EscapeDataString(code.Trim().ToUpperInvariant())}";
   using var generator = new QRCodeGenerator(); using var data = generator.CreateQrCode(url, QRCodeGenerator.ECCLevel.Q); var svg = new SvgQRCode(data).GetGraphic(8);
   return Results.Content(svg, "image/svg+xml");
 });
 app.MapGet("/api/landmarks/{id}/qr", (string id, HttpRequest request) => {
   if (!new[] { "E1", "E2", "ENTRY" }.Contains(id)) return Results.NotFound();
   var url = $"{request.Scheme}://{request.Host}/?origin={id}";
   using var generator = new QRCodeGenerator(); using var data = generator.CreateQrCode(url, QRCodeGenerator.ECCLevel.Q);
   return Results.Content(new SvgQRCode(data).GetGraphic(8), "image/svg+xml");
 });
 app.MapPost("/api/events", async (CameraEvent input, Producer producer) => {
   if (string.IsNullOrWhiteSpace(input.EventId) || input.EventId.Length > 100 || string.IsNullOrWhiteSpace(input.Plate) || input.Plate.Length > 30 || !new[] { "entry", "location", "exit" }.Contains(input.Type)) return Results.BadRequest(new { message = "Cần eventId, plate và type hợp lệ (entry, location, exit)." });
   if (input.Type == "location" && !Database.Spots.Contains(input.Spot ?? "")) return Results.BadRequest(new { message = "Vị trí không hợp lệ." });
   var normalized = input with { Plate = input.Plate.Trim().ToUpperInvariant(), TicketCode = string.IsNullOrWhiteSpace(input.TicketCode) && input.Type == "entry" ? "PF-" + Convert.ToHexString(RandomNumberGenerator.GetBytes(12)) : input.TicketCode?.Trim().ToUpperInvariant() };
   try { await producer.Send(normalized); return Results.Accepted($"/api/events/{Uri.EscapeDataString(input.EventId)}", new { eventId = input.EventId, ticketCode = normalized.TicketCode, status = "queued" }); }
   catch (ProduceException<string,string>) { return Results.Problem("Không thể gửi event đến Kafka.", statusCode: 503); }
 });
 app.MapGet("/api/events/{id}", async (string id, Database db) => await db.EventStatus(id) is { } status ? Results.Ok(status) : Results.NotFound(new { message = "Event đang chờ xử lý hoặc không tồn tại." }));
 app.MapPost("/api/alerts/{id}/resolve", async (string id, Database db) => await db.Resolve(id) ? Results.Ok(new { resolved = true }) : Results.NotFound());
}
await app.RunAsync();
record Settings(string Database, string Kafka, string Redis);
record CameraEvent(string EventId, string Type, string Plate, string? Spot, string? TicketCode);
record Ticket(string Code, string Plate, string? Spot, string Status, DateTimeOffset EnteredAt, DateTimeOffset? LocatedAt, string Source);
record Alert(string Id, string Title, string Detail, DateTimeOffset CreatedAt, bool Resolved);
record EventResult(string EventId, string Status, string? Error);
record Snapshot(List<Ticket> Tickets, List<Alert> Alerts);

sealed class Producer : IDisposable {
 readonly IProducer<string,string> producer;
 public Producer(Settings s) => producer = new ProducerBuilder<string,string>(new ProducerConfig { BootstrapServers = s.Kafka, Acks = Acks.All, EnableIdempotence = true, MessageTimeoutMs = 10000 }).Build();
 public Task Send(CameraEvent e) => producer.ProduceAsync("vehicle-events", new Message<string,string> { Key = e.Plate, Value = JsonSerializer.Serialize(e) });
 public Task SendHome(HomeEvent e) => producer.ProduceAsync("home-events", new Message<string,string> { Key = e.CameraId, Value = JsonSerializer.Serialize(e) });
 public Task SendHomeDeadLetter(string value) => producer.ProduceAsync("home-events-dead-letter", new Message<string,string> { Key = "invalid", Value = value });
 public Task SendDeadLetter(string value) => producer.ProduceAsync("vehicle-events-dead-letter", new Message<string,string> { Key = "invalid", Value = value });
 public void Dispose() => producer.Dispose();
}
sealed class TicketCache(Settings settings) {
 ConnectionMultiplexer? connection; readonly SemaphoreSlim gate = new(1,1);
 async Task<IDatabase?> GetDb() { try { if (connection?.IsConnected == true) return connection.GetDatabase(); await gate.WaitAsync(); try { if (connection?.IsConnected != true) { connection?.Dispose(); connection = await ConnectionMultiplexer.ConnectAsync(settings.Redis + ",abortConnect=false,connectTimeout=1000,syncTimeout=1000"); } return connection.IsConnected ? connection.GetDatabase() : null; } finally { gate.Release(); } } catch { return null; } }
 public async Task<Ticket?> Get(string code) { try { var db=await GetDb(); var val=db is null ? RedisValue.Null : await db.StringGetAsync("ticket:"+code); return val.IsNullOrEmpty ? null : JsonSerializer.Deserialize<Ticket>((string)val!); } catch { return null; } }
 public async Task Put(Ticket t) { try { var db=await GetDb(); if(db is not null) await db.StringSetAsync("ticket:"+t.Code, JsonSerializer.Serialize(t), TimeSpan.FromSeconds(15)); } catch {} }
 public async Task Invalidate(string code) { try { var db=await GetDb(); if(db is not null) await db.KeyDeleteAsync("ticket:"+code); } catch {} }
}
sealed class Database(Settings settings) {
 public static readonly HashSet<string> Spots = ["A-12","A-18","B-08","B-16","C-23","C-27"];
 public async Task<NpgsqlConnection> Open() { var c=new NpgsqlConnection(settings.Database); await c.OpenAsync(); return c; }
 public async Task Initialize() { for(var i=0;;i++) try { await using var c=await Open(); await using var lockCmd=new NpgsqlCommand("SELECT pg_advisory_lock(918273)",c); await lockCmd.ExecuteNonQueryAsync(); await using var cmd=new NpgsqlCommand(Schema,c); await cmd.ExecuteNonQueryAsync(); return; } catch when(i<30) { await Task.Delay(2000); } }
 const string Schema = """
 CREATE TABLE IF NOT EXISTS tickets(code text primary key, plate text not null, spot text, status text not null, entered_at timestamptz not null, located_at timestamptz, source text not null);
 CREATE UNIQUE INDEX IF NOT EXISTS active_plate ON tickets(plate) WHERE status='active';
 CREATE UNIQUE INDEX IF NOT EXISTS active_spot ON tickets(spot) WHERE status='active' AND spot IS NOT NULL;
 CREATE TABLE IF NOT EXISTS alerts(id text primary key, title text not null, detail text not null, created_at timestamptz not null, resolved boolean not null default false, ticket_code text, kind text);
 CREATE UNIQUE INDEX IF NOT EXISTS alert_ticket_kind ON alerts(ticket_code,kind) WHERE ticket_code IS NOT NULL;
 CREATE TABLE IF NOT EXISTS watchlist(plate text primary key, reason text not null);
 INSERT INTO watchlist VALUES ('DEMO-WATCH','Demo watchlist') ON CONFLICT DO NOTHING;
 CREATE TABLE IF NOT EXISTS processed_events(event_id text primary key, status text not null, error text, processed_at timestamptz not null default now());
 INSERT INTO tickets VALUES ('PF-2024','51A-12345','C-23','active',now()-interval '87 minutes',now()-interval '79 minutes','Camera khu C · mô phỏng'),('PF-3841','59B-56789','A-12','active',now()-interval '38 minutes',now()-interval '34 minutes','Nhân viên xác nhận'),('PF-5108','30G-88990','B-08','active',now()-interval '18 minutes',now()-interval '15 minutes','Camera khu B · mô phỏng') ON CONFLICT DO NOTHING;
 INSERT INTO alerts(id,title,detail,created_at,resolved) VALUES ('alert-1','Xe trong danh sách theo dõi','Biển số 30G-88990 được ghi nhận tại khu B.',now()-interval '15 minutes',false) ON CONFLICT DO NOTHING;
 """;
 static Ticket ReadTicket(NpgsqlDataReader r) => new(r.GetString(0),r.GetString(1),r.IsDBNull(2)?null:r.GetString(2),r.GetString(3),r.GetFieldValue<DateTimeOffset>(4),r.IsDBNull(5)?null:r.GetFieldValue<DateTimeOffset>(5),r.GetString(6));
 public async Task<Ticket?> FindTicket(string code) { await using var c=await Open(); await using var cmd=new NpgsqlCommand("SELECT code,plate,spot,status,entered_at,located_at,source FROM tickets WHERE code=@code AND status='active'",c); cmd.Parameters.AddWithValue("code",code); await using var r=await cmd.ExecuteReaderAsync(); return await r.ReadAsync()?ReadTicket(r):null; }
 public async Task<Snapshot> Snapshot() { var tickets=new List<Ticket>();var alerts=new List<Alert>();await using var c=await Open();await using(var cmd=new NpgsqlCommand("SELECT code,plate,spot,status,entered_at,located_at,source FROM tickets ORDER BY entered_at DESC LIMIT 500",c)) await using(var r=await cmd.ExecuteReaderAsync()) while(await r.ReadAsync())tickets.Add(ReadTicket(r)); await using(var cmd=new NpgsqlCommand("SELECT id,title,detail,created_at,resolved FROM alerts ORDER BY created_at DESC LIMIT 100",c)) await using(var r=await cmd.ExecuteReaderAsync()) while(await r.ReadAsync())alerts.Add(new(r.GetString(0),r.GetString(1),r.GetString(2),r.GetFieldValue<DateTimeOffset>(3),r.GetBoolean(4)));return new(tickets,alerts); }
 public async Task<EventResult?> EventStatus(string id) { await using var c=await Open();await using var cmd=new NpgsqlCommand("SELECT event_id,status,error FROM processed_events WHERE event_id=@id",c);cmd.Parameters.AddWithValue("id",id);await using var r=await cmd.ExecuteReaderAsync();return await r.ReadAsync()?new(r.GetString(0),r.GetString(1),r.IsDBNull(2)?null:r.GetString(2)):null; }
 public async Task<bool> Resolve(string id) { await using var c=await Open();await using var cmd=new NpgsqlCommand("UPDATE alerts SET resolved=true WHERE id=@id",c);cmd.Parameters.AddWithValue("id",id);return await cmd.ExecuteNonQueryAsync()>0; }
 public async Task<string?> Process(CameraEvent e) { await using var c=await Open();await using var tx=await c.BeginTransactionAsync();
   await using(var add=new NpgsqlCommand("INSERT INTO processed_events(event_id,status) VALUES(@id,'processing') ON CONFLICT DO NOTHING",c,tx)){add.Parameters.AddWithValue("id",e.EventId);if(await add.ExecuteNonQueryAsync()==0){await tx.CommitAsync();return null;}}
   string? code=null;string? error=null;
   await using(var find=new NpgsqlCommand("SELECT code FROM tickets WHERE plate=@plate AND status='active'",c,tx)){find.Parameters.AddWithValue("plate",e.Plate);code=(string?)await find.ExecuteScalarAsync();}
   if(e.Type=="entry" && code is not null) error="Xe đã có lượt gửi đang hoạt động.";
   else if(e.Type!="entry" && code is null) error="Không tìm thấy lượt gửi đang hoạt động.";
   else if(e.Type=="location") { await using var check=new NpgsqlCommand("SELECT count(*) FROM tickets WHERE spot=@spot AND status='active' AND plate<>@plate",c,tx);check.Parameters.AddWithValue("spot",e.Spot!);check.Parameters.AddWithValue("plate",e.Plate);if((long)(await check.ExecuteScalarAsync())!>0)error="Vị trí đã có xe khác."; }
   if(error is null && e.Type=="entry") {code=e.TicketCode;await using var check=new NpgsqlCommand("SELECT count(*) FROM tickets WHERE code=@code",c,tx);check.Parameters.AddWithValue("code",code!);if((long)(await check.ExecuteScalarAsync())!>0)error="Mã vé đã được sử dụng.";}
   if(error is null) {
     var sql=e.Type switch {"entry"=>"INSERT INTO tickets(code,plate,status,entered_at,source) VALUES(@code,@plate,'active',now(),'Camera cổng · mô phỏng')", "location"=>"UPDATE tickets SET spot=@spot,located_at=now(),source='Camera khu vực · mô phỏng' WHERE code=@code",_=>"UPDATE tickets SET status='exited' WHERE code=@code"};
     await using var update=new NpgsqlCommand(sql,c,tx);update.Parameters.AddWithValue("code",code!);update.Parameters.AddWithValue("plate",e.Plate);update.Parameters.AddWithValue("spot",(object?)e.Spot ?? DBNull.Value);await update.ExecuteNonQueryAsync();
     if (e.Type == "entry") { await using var alert = new NpgsqlCommand("INSERT INTO alerts(id,title,detail,created_at,ticket_code,kind) SELECT 'watch-'||@code,'Xe trong danh sách theo dõi','Biển số '||@plate||' có trong watchlist.',now(),@code,'watchlist' FROM watchlist WHERE plate=@plate ON CONFLICT DO NOTHING",c,tx); alert.Parameters.AddWithValue("code",code!); alert.Parameters.AddWithValue("plate",e.Plate); await alert.ExecuteNonQueryAsync(); }
   }
   await using(var finish=new NpgsqlCommand("UPDATE processed_events SET status=@status,error=@error WHERE event_id=@id",c,tx)){finish.Parameters.AddWithValue("status",error is null?"processed":"rejected");finish.Parameters.AddWithValue("error",(object?)error??DBNull.Value);finish.Parameters.AddWithValue("id",e.EventId);await finish.ExecuteNonQueryAsync();}
   await tx.CommitAsync();return code;
 }
 public async Task CreateOverstayAlerts() { await using var c=await Open();await using var cmd=new NpgsqlCommand("INSERT INTO alerts(id,title,detail,created_at,ticket_code,kind) SELECT 'overstay-'||code,'Xe đỗ quá thời gian','Xe '||plate||' đã đỗ quá 2 giờ.',now(),code,'overstay' FROM tickets WHERE status='active' AND entered_at < now()-interval '2 hours' ON CONFLICT DO NOTHING",c);await cmd.ExecuteNonQueryAsync(); }
}
sealed class EventWorker(Settings s, Database db, TicketCache cache, Producer producer, ILogger<EventWorker> log) : BackgroundService {
 protected override async Task ExecuteAsync(CancellationToken stoppingToken) {
  using var consumer=new ConsumerBuilder<string,string>(new ConsumerConfig { BootstrapServers=s.Kafka, GroupId="parkfind-workers", AutoOffsetReset=AutoOffsetReset.Earliest, EnableAutoCommit=false, EnableAutoOffsetStore=false }).Build();consumer.Subscribe("vehicle-events");var nextAlert=DateTime.UtcNow;
  while(!stoppingToken.IsCancellationRequested) { try {
    if(DateTime.UtcNow>=nextAlert){await db.CreateOverstayAlerts();nextAlert=DateTime.UtcNow.AddSeconds(30);}
    var message=consumer.Consume(TimeSpan.FromSeconds(1));if(message is null)continue;
    CameraEvent? e;try { e=JsonSerializer.Deserialize<CameraEvent>(message.Message.Value); if(e is null || string.IsNullOrWhiteSpace(e.EventId) || string.IsNullOrWhiteSpace(e.Plate) || !new[]{"entry","location","exit"}.Contains(e.Type) || (e.Type=="entry" && string.IsNullOrWhiteSpace(e.TicketCode)) || (e.Type=="location" && !Database.Spots.Contains(e.Spot??""))) throw new JsonException("Invalid event"); } catch(JsonException ex) { log.LogError(ex,"Invalid message at {Offset}; sending to dead-letter topic",message.Offset); await producer.SendDeadLetter(message.Message.Value); consumer.Commit(message);continue; }
    var code=await db.Process(e); if(code is not null)await cache.Invalidate(code);consumer.Commit(message);
   } catch(OperationCanceledException) when(stoppingToken.IsCancellationRequested){break;} catch(Exception ex){log.LogError(ex,"Processing failed; retrying without committing offset");await Task.Delay(2000,stoppingToken);consumer.Unsubscribe();consumer.Subscribe("vehicle-events");} }
  consumer.Close();
 }
}

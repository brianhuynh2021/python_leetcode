using System.Net.Http.Json;
using System.Text.Json;
using Confluent.Kafka;
using Microsoft.Data.Sqlite;

static class GatewayApp {
 public static async Task Run(string[] args) {
  var builder=WebApplication.CreateBuilder(args);
  builder.Services.AddSingleton<GatewayStore>();builder.Services.AddSingleton<GatewayState>();builder.Services.AddHostedService<GatewayPublisher>();
  var app=builder.Build();await app.Services.GetRequiredService<GatewayStore>().Initialize();
  app.MapGet("/health",()=>Results.Ok(new {status="ok", storage="sqlite"}));
  app.MapGet("/status",async (GatewayStore store,GatewayState state)=>Results.Ok(await store.Status(state)));
  app.MapPost("/events",async (HomeEvent e,GatewayStore store)=>{
   if(!HomeSecurity.Valid(e)||!new[]{"front","gate","back"}.Contains(e.CameraId)||e.OccurredAt<DateTimeOffset.UtcNow.AddDays(-1)||e.OccurredAt>DateTimeOffset.UtcNow.AddDays(1))return Results.BadRequest(new {message="Event không hợp lệ hoặc camera không tồn tại."});
   var result=await store.Enqueue(e);return result switch { EnqueueResult.Conflict=>Results.Conflict(new {message="Event ID đã được dùng cho nội dung khác."}), EnqueueResult.Duplicate=>Results.Ok(new {eventId=e.EventId,status="already_queued"}), _=>Results.Accepted($"/events/{Uri.EscapeDataString(e.EventId)}",new {eventId=e.EventId,status="queued_locally"}) };
  });
  app.MapPut("/connection",async (GatewayControl input,GatewayStore store)=>{await store.SetPaused(input.Paused);return Results.Ok(new {paused=input.Paused});});
  await app.RunAsync();
 }
}
record GatewayControl(bool Paused);
enum EnqueueResult { Inserted,Duplicate,Conflict }
record GatewayStatus(long Pending, long Published, bool Paused, string BrokerState, DateTimeOffset? LastBrokerCheck, DateTimeOffset? LastPublished, string? LastError);
record QueuedEvent(long Sequence, string EventId, string Payload);
sealed class GatewayState {
 readonly object sync=new();string brokerState="checking";DateTimeOffset? lastCheck;string? error;
 public void Checked(bool ok,string? message=null){lock(sync){brokerState=ok?"online":"offline";lastCheck=DateTimeOffset.UtcNow;error=message;}}
 public (string,DateTimeOffset?,string?) Read(){lock(sync)return(brokerState,lastCheck,error);}
}
sealed class GatewayStore {
 readonly string connectionString;
 public GatewayStore(){var path=Environment.GetEnvironmentVariable("GATEWAY_DB")??Path.Combine(AppContext.BaseDirectory,"gateway-data","gateway.db");Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);connectionString=new SqliteConnectionStringBuilder{DataSource=path,DefaultTimeout=10}.ToString();}
 async Task<SqliteConnection> Open(){var c=new SqliteConnection(connectionString);await c.OpenAsync();await using var settings=c.CreateCommand();settings.CommandText="PRAGMA busy_timeout=10000; PRAGMA synchronous=FULL;";await settings.ExecuteNonQueryAsync();return c;}
 public async Task Initialize(){await using var c=await Open();await using var q=c.CreateCommand();q.CommandText="""
 PRAGMA journal_mode=WAL;
 CREATE TABLE IF NOT EXISTS outbox(seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL UNIQUE, payload TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL, published_at TEXT);
 CREATE INDEX IF NOT EXISTS outbox_pending ON outbox(state,seq);
 CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
 INSERT OR IGNORE INTO settings VALUES('paused','false');
 """;await q.ExecuteNonQueryAsync();}
 public async Task<EnqueueResult> Enqueue(HomeEvent e){var payload=JsonSerializer.Serialize(e);await using var c=await Open();await using var q=c.CreateCommand();q.CommandText="INSERT INTO outbox(event_id,payload,created_at) VALUES($id,$payload,$at) ON CONFLICT(event_id) DO NOTHING";q.Parameters.AddWithValue("$id",e.EventId);q.Parameters.AddWithValue("$payload",payload);q.Parameters.AddWithValue("$at",DateTimeOffset.UtcNow.ToString("O"));if(await q.ExecuteNonQueryAsync()>0)return EnqueueResult.Inserted;await using var existing=c.CreateCommand();existing.CommandText="SELECT payload FROM outbox WHERE event_id=$id";existing.Parameters.AddWithValue("$id",e.EventId);return (string?)await existing.ExecuteScalarAsync()==payload?EnqueueResult.Duplicate:EnqueueResult.Conflict;}
 public async Task<bool> Paused(){await using var c=await Open();await using var q=c.CreateCommand();q.CommandText="SELECT value FROM settings WHERE key='paused'";return (string?)await q.ExecuteScalarAsync()=="true";}
 public async Task SetPaused(bool value){await using var c=await Open();await using var q=c.CreateCommand();q.CommandText="UPDATE settings SET value=$value WHERE key='paused'";q.Parameters.AddWithValue("$value",value?"true":"false");await q.ExecuteNonQueryAsync();}
 public async Task<QueuedEvent?> Next(){await using var c=await Open();await using var q=c.CreateCommand();q.CommandText="SELECT seq,event_id,payload FROM outbox WHERE state='pending' ORDER BY seq LIMIT 1";await using var r=await q.ExecuteReaderAsync();return await r.ReadAsync()?new(r.GetInt64(0),r.GetString(1),r.GetString(2)):null;}
 public async Task MarkPublished(long seq){await using var c=await Open();await using var q=c.CreateCommand();q.CommandText="UPDATE outbox SET state='published',published_at=$at WHERE seq=$seq AND state='pending'";q.Parameters.AddWithValue("$at",DateTimeOffset.UtcNow.ToString("O"));q.Parameters.AddWithValue("$seq",seq);await q.ExecuteNonQueryAsync();}
 public async Task<GatewayStatus> Status(GatewayState state){await using var c=await Open();await using var q=c.CreateCommand();q.CommandText="SELECT (SELECT count(*) FROM outbox WHERE state='pending'),(SELECT count(*) FROM outbox WHERE state='published'),(SELECT value FROM settings WHERE key='paused'),(SELECT max(published_at) FROM outbox)";await using var r=await q.ExecuteReaderAsync();await r.ReadAsync();var (broker,check,error)=state.Read();return new(r.GetInt64(0),r.GetInt64(1),r.GetString(2)=="true",broker,check,r.IsDBNull(3)?null:DateTimeOffset.Parse(r.GetString(3)),error);}
}
sealed class GatewayPublisher(GatewayStore store, GatewayState state, ILogger<GatewayPublisher> log) : BackgroundService {
 protected override async Task ExecuteAsync(CancellationToken stop){var brokers=Environment.GetEnvironmentVariable("KAFKA_BOOTSTRAP")??"localhost:9092";
  using var producer=new ProducerBuilder<string,string>(new ProducerConfig{BootstrapServers=brokers,Acks=Acks.All,EnableIdempotence=true,MessageTimeoutMs=10000}).Build();using var admin=new AdminClientBuilder(new AdminClientConfig{BootstrapServers=brokers,SocketTimeoutMs=2000}).Build();var nextCheck=DateTime.MinValue;
  while(!stop.IsCancellationRequested)try {
   if(await store.Paused()){await Task.Delay(1000,stop);continue;}
   if(DateTime.UtcNow>=nextCheck){try{var metadata=admin.GetMetadata(TimeSpan.FromSeconds(2));state.Checked(metadata.Brokers.Count>0);}catch(Exception){state.Checked(false,"Không kết nối được Kafka.");}nextCheck=DateTime.UtcNow.AddSeconds(5);}
   var item=await store.Next();if(item is null){await Task.Delay(1000,stop);continue;}
   var e=JsonSerializer.Deserialize<HomeEvent>(item.Payload)!;
   await producer.ProduceAsync("home-events",new Message<string,string>{Key=e.CameraId,Value=item.Payload},stop);
   await store.MarkPublished(item.Sequence);state.Checked(true);
  }catch(OperationCanceledException) when(stop.IsCancellationRequested){break;}catch(Exception ex){state.Checked(false,"Chưa gửi được event; gateway sẽ thử lại.");log.LogWarning(ex,"Gateway delivery failed; event remains in local outbox");await Task.Delay(2000,stop);}
 }
}
static class GatewayProxy {
 public static void MapGatewayProxy(this WebApplication app){
  app.MapGet("/api/gateway/status",(IHttpClientFactory clients)=>Forward(clients,HttpMethod.Get,"status",null));
  app.MapPost("/api/gateway/events",(HomeEvent input,IHttpClientFactory clients)=>Forward(clients,HttpMethod.Post,"events",input));
  app.MapPut("/api/gateway/connection",(GatewayControl input,IHttpClientFactory clients)=>Forward(clients,HttpMethod.Put,"connection",input));
 }
 static async Task<IResult> Forward(IHttpClientFactory clients,HttpMethod method,string path,object? body){try{using var request=new HttpRequestMessage(method,path);if(body is not null)request.Content=JsonContent.Create(body);using var response=await clients.CreateClient("gateway").SendAsync(request);return Results.Content(await response.Content.ReadAsStringAsync(),"application/json",statusCode:(int)response.StatusCode);}catch(HttpRequestException){return Results.Json(new {message="Không kết nối được gateway cục bộ."},statusCode:503);}catch(TaskCanceledException){return Results.Json(new {message="Gateway không phản hồi."},statusCode:503);}}
}

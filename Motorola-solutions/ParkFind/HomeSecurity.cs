using System.Text.Json;
using Confluent.Kafka;
using Npgsql;

record HomeEvent(string EventId, string CameraId, string Type, DateTimeOffset OccurredAt, int DurationSeconds, string? Plate);
record HomeRule(bool PersonEnabled, bool UnknownEnabled, bool DepartureEnabled, bool OfflineEnabled, int StartHour, int EndHour, int MinimumSeconds);
record HomeCamera(string Id, string Name, string Zone, DateTimeOffset? LastSeen, bool Online);
record HomeIncident(string EventId, string Camera, string Zone, string Type, DateTimeOffset OccurredAt, int DurationSeconds, string? Plate);
record HomeAlert(string Id, string Camera, string Zone, string Title, string Detail, DateTimeOffset CreatedAt, string Status);
record HomeSnapshot(HomeRule Rule, List<HomeCamera> Cameras, List<HomeIncident> Incidents, List<HomeAlert> Alerts);

static class HomeEndpoints {
 public static void MapHomeSecurity(this WebApplication app) {
  app.MapGet("/api/home", async (HomeSecurity db) => Results.Ok(await db.Snapshot()));
  app.MapPut("/api/home/rule", async (HomeRule rule, HomeSecurity db) => {
   if(rule.StartHour is < 0 or > 23 || rule.EndHour is < 0 or > 23 || rule.MinimumSeconds is < 1 or > 3600) return Results.BadRequest(new { message="Giờ từ 0 đến 23; thời gian tối thiểu từ 1 đến 3600 giây." });
   await db.UpdateRule(rule); return Results.Ok(rule);
  });
  app.MapPost("/api/home/events", async (HomeEvent e, HomeSecurity db, Producer producer) => {
   if(!HomeSecurity.Valid(e) || e.OccurredAt < DateTimeOffset.UtcNow.AddDays(-1) || e.OccurredAt > DateTimeOffset.UtcNow.AddDays(1) || !await db.HasCamera(e.CameraId)) return Results.BadRequest(new { message="Event không hợp lệ hoặc camera không tồn tại." });
   try { await producer.SendHome(e);return Results.Accepted($"/api/events/{Uri.EscapeDataString(e.EventId)}",new {eventId=e.EventId,status="queued"}); }
   catch(ProduceException<string,string>) { return Results.Problem("Không thể gửi event đến Kafka.",statusCode:503); }
  });
  app.MapPost("/api/home/alerts/{id}/review", async (string id, ReviewInput input, HomeSecurity db) => {
   if(input.Status is not ("reviewed" or "false_alarm")) return Results.BadRequest(new {message="Trạng thái không hợp lệ."});
   return await db.Review(id,input.Status) ? Results.Ok(new {status=input.Status}) : Results.NotFound();
  });
 }
}
record ReviewInput(string Status);
sealed class HomeSecurity(Database database) {
 public static bool Valid(HomeEvent? e) => e is not null && !string.IsNullOrWhiteSpace(e.EventId) && e.EventId.Length<=100 && !string.IsNullOrWhiteSpace(e.CameraId) && e.CameraId.Length<=50 && e.Type is "heartbeat" or "person_near_vehicle" or "unknown_vehicle" or "vehicle_departed" && e.OccurredAt != default && e.DurationSeconds is >= 0 and <= 3600 && (e.Plate is null || e.Plate.Length<=30);
 public async Task Initialize() { await using var c=await database.Open();await using var l=new NpgsqlCommand("SELECT pg_advisory_lock(918274)",c);await l.ExecuteNonQueryAsync();await using var cmd=new NpgsqlCommand("""
 CREATE TABLE IF NOT EXISTS home_cameras(id text primary key,name text not null,zone text not null,last_seen timestamptz);
 CREATE TABLE IF NOT EXISTS home_rules(id int primary key,person_enabled boolean not null,unknown_enabled boolean not null,departure_enabled boolean not null,offline_enabled boolean not null,start_hour int not null,end_hour int not null,minimum_seconds int not null);
 CREATE TABLE IF NOT EXISTS home_events(event_id text primary key,camera_id text not null references home_cameras(id),type text not null,occurred_at timestamptz not null,duration_seconds int not null,plate text);
 CREATE TABLE IF NOT EXISTS home_alerts(id text primary key,camera_id text not null references home_cameras(id),title text not null,detail text not null,created_at timestamptz not null,status text not null default 'open',kind text not null,bucket bigint not null, UNIQUE(camera_id,kind,bucket));
 INSERT INTO home_cameras VALUES ('front','Camera sân trước','Sân trước',now()),('gate','Camera cổng','Cổng và trước nhà',now()),('back','Camera sau nhà','Sau nhà',now()) ON CONFLICT DO NOTHING;
 INSERT INTO home_rules VALUES (1,true,true,true,true,23,5,30) ON CONFLICT DO NOTHING;
 """,c);await cmd.ExecuteNonQueryAsync(); }
 public async Task<bool> HasCamera(string id) {await using var c=await database.Open();await using var q=new NpgsqlCommand("SELECT EXISTS(SELECT 1 FROM home_cameras WHERE id=@id)",c);q.Parameters.AddWithValue("id",id);return (bool)(await q.ExecuteScalarAsync())!;}
 public async Task UpdateRule(HomeRule r) {await using var c=await database.Open();await using var q=new NpgsqlCommand("UPDATE home_rules SET person_enabled=@person,unknown_enabled=@unknown,departure_enabled=@departure,offline_enabled=@offline,start_hour=@start,end_hour=@end,minimum_seconds=@seconds WHERE id=1",c);q.Parameters.AddWithValue("person",r.PersonEnabled);q.Parameters.AddWithValue("unknown",r.UnknownEnabled);q.Parameters.AddWithValue("departure",r.DepartureEnabled);q.Parameters.AddWithValue("offline",r.OfflineEnabled);q.Parameters.AddWithValue("start",r.StartHour);q.Parameters.AddWithValue("end",r.EndHour);q.Parameters.AddWithValue("seconds",r.MinimumSeconds);await q.ExecuteNonQueryAsync();}
 static HomeRule ReadRule(NpgsqlDataReader r) => new(r.GetBoolean(0),r.GetBoolean(1),r.GetBoolean(2),r.GetBoolean(3),r.GetInt32(4),r.GetInt32(5),r.GetInt32(6));
 public async Task<HomeSnapshot> Snapshot() {await using var c=await database.Open();HomeRule rule;var cameras=new List<HomeCamera>();var events=new List<HomeIncident>();var alerts=new List<HomeAlert>();
  await using(var q=new NpgsqlCommand("SELECT person_enabled,unknown_enabled,departure_enabled,offline_enabled,start_hour,end_hour,minimum_seconds FROM home_rules WHERE id=1",c)) await using(var r=await q.ExecuteReaderAsync()){await r.ReadAsync();rule=ReadRule(r);}
  await using(var q=new NpgsqlCommand("SELECT id,name,zone,last_seen,last_seen > now()-interval '5 minutes' FROM home_cameras ORDER BY id",c)) await using(var r=await q.ExecuteReaderAsync()) while(await r.ReadAsync()) cameras.Add(new(r.GetString(0),r.GetString(1),r.GetString(2),r.IsDBNull(3)?null:r.GetFieldValue<DateTimeOffset>(3),!r.IsDBNull(4)&&r.GetBoolean(4)));
  await using(var q=new NpgsqlCommand("SELECT e.event_id,c.name,c.zone,e.type,e.occurred_at,e.duration_seconds,e.plate FROM home_events e JOIN home_cameras c ON c.id=e.camera_id WHERE e.type <> 'heartbeat' ORDER BY e.occurred_at DESC LIMIT 100",c)) await using(var r=await q.ExecuteReaderAsync()) while(await r.ReadAsync())events.Add(new(r.GetString(0),r.GetString(1),r.GetString(2),r.GetString(3),r.GetFieldValue<DateTimeOffset>(4),r.GetInt32(5),r.IsDBNull(6)?null:r.GetString(6)));
  await using(var q=new NpgsqlCommand("SELECT a.id,c.name,c.zone,a.title,a.detail,a.created_at,a.status FROM home_alerts a JOIN home_cameras c ON c.id=a.camera_id ORDER BY a.created_at DESC LIMIT 100",c)) await using(var r=await q.ExecuteReaderAsync()) while(await r.ReadAsync())alerts.Add(new(r.GetString(0),r.GetString(1),r.GetString(2),r.GetString(3),r.GetString(4),r.GetFieldValue<DateTimeOffset>(5),r.GetString(6)));
  return new(rule,cameras,events,alerts);
 }
 public async Task<bool> Review(string id,string status){await using var c=await database.Open();await using var q=new NpgsqlCommand("UPDATE home_alerts SET status=@status WHERE id=@id",c);q.Parameters.AddWithValue("status",status);q.Parameters.AddWithValue("id",id);return await q.ExecuteNonQueryAsync()>0;}
 public async Task Process(HomeEvent e) {await using var c=await database.Open();await using var tx=await c.BeginTransactionAsync();
  await using(var q=new NpgsqlCommand("INSERT INTO processed_events(event_id,status) VALUES(@id,'processing') ON CONFLICT DO NOTHING",c,tx)){q.Parameters.AddWithValue("id",e.EventId);if(await q.ExecuteNonQueryAsync()==0){await tx.CommitAsync();return;}}
  await using(var q=new NpgsqlCommand("INSERT INTO home_events(event_id,camera_id,type,occurred_at,duration_seconds,plate) VALUES(@id,@camera,@type,@at,@duration,@plate)",c,tx)){q.Parameters.AddWithValue("id",e.EventId);q.Parameters.AddWithValue("camera",e.CameraId);q.Parameters.AddWithValue("type",e.Type);q.Parameters.AddWithValue("at",e.OccurredAt.ToUniversalTime());q.Parameters.AddWithValue("duration",e.DurationSeconds);q.Parameters.AddWithValue("plate",(object?)e.Plate??DBNull.Value);await q.ExecuteNonQueryAsync();}
  await using(var q=new NpgsqlCommand("UPDATE home_cameras SET last_seen=now() WHERE id=@camera",c,tx)){q.Parameters.AddWithValue("camera",e.CameraId);await q.ExecuteNonQueryAsync();}
  HomeRule rule;await using(var q=new NpgsqlCommand("SELECT person_enabled,unknown_enabled,departure_enabled,offline_enabled,start_hour,end_hour,minimum_seconds FROM home_rules WHERE id=1",c,tx))await using(var r=await q.ExecuteReaderAsync()){await r.ReadAsync();rule=ReadRule(r);}
  var hour=e.OccurredAt.ToOffset(TimeSpan.FromHours(7)).Hour;var inWindow=rule.StartHour==rule.EndHour || (rule.StartHour<rule.EndHour? hour>=rule.StartHour&&hour<rule.EndHour:hour>=rule.StartHour||hour<rule.EndHour);
  var triggered=e.Type switch {"person_near_vehicle" => rule.PersonEnabled&&inWindow&&e.DurationSeconds>=rule.MinimumSeconds,"unknown_vehicle"=>rule.UnknownEnabled,"vehicle_departed"=>rule.DepartureEnabled,_=>false};
  if(triggered){var title=e.Type switch {"person_near_vehicle"=>"Có người gần xe","unknown_vehicle"=>"Xe chưa nhận diện tại khu vực",_=>"Xe rời khu vực"};var detail=e.Type switch {"person_near_vehicle"=>$"Phát hiện người gần xe trong {e.DurationSeconds} giây. Hãy kiểm tra sự kiện.","unknown_vehicle"=>$"Xe {e.Plate ?? "chưa rõ biển số"} được ghi nhận; đây là sự kiện mô phỏng.",_=>$"Xe {e.Plate ?? "chưa rõ biển số"} rời vùng quan sát; đây là sự kiện mô phỏng."};
   await using var q=new NpgsqlCommand("INSERT INTO home_alerts(id,camera_id,title,detail,created_at,kind,bucket) VALUES(@id,@camera,@title,@detail,@at,@kind,@bucket) ON CONFLICT(camera_id,kind,bucket) DO NOTHING",c,tx);q.Parameters.AddWithValue("id",Guid.NewGuid().ToString("N"));q.Parameters.AddWithValue("camera",e.CameraId);q.Parameters.AddWithValue("title",title);q.Parameters.AddWithValue("detail",detail);q.Parameters.AddWithValue("at",e.OccurredAt.ToUniversalTime());q.Parameters.AddWithValue("kind",e.Type);q.Parameters.AddWithValue("bucket",e.OccurredAt.ToUnixTimeSeconds()/300);await q.ExecuteNonQueryAsync();}
  await using(var q=new NpgsqlCommand("UPDATE processed_events SET status='processed' WHERE event_id=@id",c,tx)){q.Parameters.AddWithValue("id",e.EventId);await q.ExecuteNonQueryAsync();}await tx.CommitAsync();
 }
 public async Task CheckOffline(){await using var c=await database.Open();await using var q=new NpgsqlCommand("""
 INSERT INTO home_alerts(id,camera_id,title,detail,created_at,kind,bucket)
 SELECT 'offline-'||id||'-'||floor(extract(epoch from last_seen))::text,id,'Camera mất kết nối','Không nhận được heartbeat trong 5 phút. Kiểm tra kết nối camera.',now(),'offline',floor(extract(epoch from last_seen))::bigint
 FROM home_cameras WHERE last_seen < now()-interval '5 minutes' AND (SELECT offline_enabled FROM home_rules WHERE id=1) ON CONFLICT DO NOTHING
 """,c);await q.ExecuteNonQueryAsync();}
}
sealed class HomeWorker(Settings s, HomeSecurity db, Producer producer, ILogger<HomeWorker> log) : BackgroundService {
 protected override async Task ExecuteAsync(CancellationToken stop){using var consumer=new ConsumerBuilder<string,string>(new ConsumerConfig{BootstrapServers=s.Kafka,GroupId="parkfind-home-workers",AutoOffsetReset=AutoOffsetReset.Earliest,EnableAutoCommit=false,EnableAutoOffsetStore=false}).Build();consumer.Subscribe("home-events");var next=DateTime.UtcNow;
  while(!stop.IsCancellationRequested)try {if(DateTime.UtcNow>=next){await db.CheckOffline();next=DateTime.UtcNow.AddSeconds(30);}var message=consumer.Consume(TimeSpan.FromSeconds(1));if(message is null)continue;HomeEvent? e;try{e=JsonSerializer.Deserialize<HomeEvent>(message.Message.Value);if(!HomeSecurity.Valid(e) || !await db.HasCamera(e!.CameraId))throw new JsonException("Invalid home event");}catch(JsonException ex){log.LogWarning(ex,"Invalid home event; sending to dead-letter topic");await producer.SendHomeDeadLetter(message.Message.Value);consumer.Commit(message);continue;}await db.Process(e!);consumer.Commit(message);
  }catch(OperationCanceledException) when(stop.IsCancellationRequested){break;}catch(Exception ex){log.LogError(ex,"Home processing failed; retrying without committing");await Task.Delay(2000,stop);consumer.Unsubscribe();consumer.Subscribe("home-events");}consumer.Close(); }
}

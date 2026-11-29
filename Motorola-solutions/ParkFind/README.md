# ParkFind — parking event processing capstone

A Vietnamese-language PWA and parking operations demo built for a backend engineering portfolio. Camera events flow through a .NET API and Kafka-compatible Redpanda into a separate .NET worker, PostgreSQL, and Redis. It uses **synthetic data**, a simulated one-floor map, and simulated camera detections.

## Start

Requirements: Docker Desktop (running) and Docker Compose. From this directory:

```bash
docker compose up -d --build
```

Open http://localhost:8080. Startup can take a minute on the first run while images download and services become healthy. To stop without deleting data: `docker compose down`. To see logs: `docker compose logs -f api worker`. PostgreSQL data remains in a Docker volume across restarts.

## Demo walkthrough

1. In **Tìm xe**, click the example `PF-2024`: it finds car `51A-12345` at C-23. Pick a landmark to see a shortest route and estimated distance.
2. In **Tổng quan bãi xe**, click **Mô phỏng xe vào**. The API publishes a new event; the page waits for worker processing and displays the generated ticket.
3. Pick a spot for the new vehicle to simulate a camera location detection. An occupied spot is rejected.
4. Click **QR** to display a ticket QR. Scanning a ticket opens the search page. The **Quét QR vé** button uses the browser's BarcodeDetector where available; otherwise enter the code or open the QR using the phone's camera.
5. Select **Xe ra** and the active ticket will no longer be found. **Cảnh báo** lets staff acknowledge alerts. A watchlist alert is created for `DEMO-WATCH` and an overstay alert for active tickets older than two hours.

Phone testing requires a host address reachable by the phone, not `localhost`. The Compose port is deliberately bound to loopback. To test on another device, change that binding and use a reachable host; camera access normally needs HTTPS or localhost. Use only fake data.

## Architecture

```text
Camera simulator / dashboard
  → ASP.NET Core API → Redpanda (Kafka API, vehicle-events)
  → .NET worker → PostgreSQL (tickets, events, alerts)
                → Redis ticket cache (15-second TTL)
Customer PWA → ASP.NET Core API → PostgreSQL / Redis
```

API acknowledges a Kafka publish with HTTP 202 and an event ID. Poll `GET /api/events/{id}` for `processed` or `rejected`. The worker inserts the event ID and applies the database changes within one transaction; a primary key suppresses duplicate delivery. It commits the Kafka offset **after** the transaction. Invalid broker messages go to `vehicle-events-dead-letter` before committing. Database failures cause a retry without committing. The worker invalidates the ticket cache after a change; Redis failure falls back to PostgreSQL, and a 15-second TTL bounds stale results if invalidation fails. Concurrent cache fill and invalidation can still serve stale data until TTL expires.

This is at-least-once delivery with idempotent database processing, **not exactly-once end-to-end**. The local single-broker setup has no high-availability guarantee. The default topic is automatically created by Redpanda; one partition preserves ordering for this demo but limits consumer parallelism. For scale, explicitly provision partitions, keep all events for a vehicle on the same key, handle cross-vehicle spot contention and measure behavior. Duplicate IDs must identify identical immutable events: resending the same ID with a different payload is a producer error and the first processed event wins.

## API examples

```bash
curl -X POST http://localhost:8080/api/events -H 'Content-Type: application/json' \
  -d '{"eventId":"demo-entry-1","type":"entry","plate":"DEMO-123","ticketCode":"PF-DEMO-123"}'
curl http://localhost:8080/api/events/demo-entry-1
curl -X POST http://localhost:8080/api/events -H 'Content-Type: application/json' \
  -d '{"eventId":"demo-location-1","type":"location","plate":"DEMO-123","spot":"C-27"}'
curl http://localhost:8080/api/tickets/PF-DEMO-123
```

Available spots: A-12, A-18, B-08, B-16, C-23, C-27. Wait for entry processing before submitting its location or exit. Use fresh event IDs for each logical event; reuse the same ID only to retry. `POST /api/alerts/{id}/resolve` marks an alert handled.

## Checks

```bash
python3 tests/integration.py
EVENTS=100 CONCURRENCY=10 python3 scripts/load_test.py
```

The integration test covers lookup, QR generation, event ingestion, duplicate delivery, occupied spot rejection, location, cache invalidation and exit. The load script measures **API acceptance latency and rate**, not end-to-end event processing; it creates synthetic vehicle records. Record machine specs, configuration, load, lag and end-to-end latency before making performance claims. GitHub Actions builds and runs the integration test using Compose when this project is in its current repository path.

## Honest limitations / next steps

- The map is a tiny hard-coded graph with invented distances; no real indoor positioning or sensor validation. The browser selects a landmark, or opens its QR link from the staff dashboard.
- QR scanning depends on browser support and camera permission. PWA caches the app shell only, not live ticket lookup. No push notifications.
- Camera/OCR is simulated; the location event supplies a spot. No AI model is integrated. No multi-floor routing.
- No authentication, authorization, rate limiting, TLS, audit trail or privacy protections. The seeded ticket is intentionally guessable, the dashboard and APIs are open, and QR links expose a bearer code. **Never use with real plates or publish on the internet.**
- No Kubernetes deployment, formal benchmark, or production monitoring. Alert rules and watchlist are simple demo rules. SQLite/JSON is no longer the source of truth; PostgreSQL is.
- For production: add identity and scoped staff/customer access, secure token lifecycle, real event sources and confidence handling, migrations, observability, retention policy, DLQ tooling, contract tests, reliability testing and a partitioning/ordering strategy.

## Home monitoring (simulated)

Open **An ninh tại nhà**. The three configured camera zones are the front yard, gate and back yard. Use **Tạo sự kiện thử** to simulate a person near a vehicle, an unknown vehicle, a vehicle leaving a zone, or a camera heartbeat. Select **01:00 giả lập** to test the default 23:00–05:00 person rule at any time of day. The timestamp is intentionally simulated, not evidence of an actual occurrence.

The rule form enables/disables each alert kind, sets the Vietnam-time person-alert window and duration threshold (equal start/end means all day). Other vehicle rules apply at all hours. Camera status uses a five-minute heartbeat timeout; the worker checks for offline cameras about every 30 seconds. Any simulated event counts as a heartbeat. Simulated cameras do not automatically send heartbeats; expect them to become offline unless events are sent. Mark an alert **Đã kiểm tra** or **Báo nhầm**. Notifications can be enabled via the button and work only while the home view remains open and the browser polls; this is not background web push.

The simulator now first saves events through the local gateway outbox; the gateway publishes them to `home-events` on Kafka, then a separate consumer stores event IDs, event history and matching alerts together in a PostgreSQL transaction before committing the offset. The direct `/api/home/events` endpoint remains available for testing the consumer without the gateway. Alerts of the same kind for the same camera are grouped into fixed five-minute event-time windows; windows can split a continuous event at their boundary. Invalid broker messages go to `home-events-dead-letter`. Camera events and rule settings can be inspected through `GET /api/home`; `PUT /api/home/rule` changes the rule, `POST /api/home/events` submits an event, and `POST /api/home/alerts/{id}/review` records a review. Event delivery status is available through `GET /api/events/{eventId}`.

```bash
python3 tests/home_integration.py
```

This home feature has **no real cameras, person detector, ALPR, video or image storage, polygon zone editor, background push, or identity system**. The fixed named camera zones and event types are synthetic, and the system cannot identify theft or guarantee safety. Only use synthetic data until access control, encrypted transport, media retention and a real camera integration are designed and implemented.

## Local-first home gateway

The gateway is a separate .NET process; it starts independently of Kafka, PostgreSQL, Redis and the main API. Its durable SQLite outbox is stored in the `gateway-data` Docker volume (not the container filesystem). The main dashboard at port 8080 proxies gateway requests; the gateway itself also accepts events at `http://localhost:8081/events` even if the main API is unavailable. Both are bound to localhost for this demo. It does not capture or store camera video.

```text
Simulated camera → local gateway → SQLite outbox → Kafka → .NET home worker → PostgreSQL
                         ↑               │
                         └── save first  └── retry when Kafka is reachable
```

To demonstrate: open **An ninh tại nhà**, click **Mô phỏng mất kết nối**, submit one or more simulated camera events, then observe **EVENT ĐANG CHỜ**. Click **Kết nối lại Kafka**; the pending count falls after Kafka acknowledges each publish and the worker eventually shows the event. The simulation pauses forwarding; it does not disconnect the physical network and a publish already in flight may still finish. Gateway and Kafka connection status are polled every five seconds while that page is open.

The gateway responds only after committing the event to SQLite (WAL and `synchronous=FULL`). A single sender publishes pending records in insertion order and marks them published after the Kafka acknowledgement. If it crashes between publish and marking, the same event ID can be sent again; the worker's PostgreSQL uniqueness constraint prevents duplicate effects. The gateway rejects reuse of an ID with different content. **Published means Kafka acknowledged the message, not that the consumer finished processing it.** `GET /api/events/{id}` checks the latter. Broker status is a periodically refreshed connectivity observation and can briefly lag behind reality.

```bash
python3 tests/gateway_integration.py
```

This test stops and restarts the project’s Kafka container and gateway and checks durable queueing, broker recovery, duplicate IDs and end-to-end processing. It always tries to start Kafka again if interrupted by a test failure. Do not run it while depending on this local demo for another task. To stop the project without erasing saved data use `docker compose down`; `docker compose down -v` deletes the demo's PostgreSQL and gateway volumes.

SQLite cannot protect against storage failure, a full disk, a deleted volume, power loss exceeding device guarantees, or theft of the local device. The queue currently grows without an automatic retention policy. Losing Internet alone does not interrupt this setup when all services remain reachable over the local Docker network. There is no remote monitoring, camera adapter, 4G failover, UPS integration or real video recording. The demo gateway and APIs have no authentication; do not expose them to untrusted networks or real cameras.

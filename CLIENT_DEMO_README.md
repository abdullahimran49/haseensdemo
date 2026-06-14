# People Flow Analytics Demo

This demo shows how existing store, mall, office, airport, or public-space cameras can be turned into a real-time analytics system for people movement, crowd density, entry/exit counting, and customer behavior insights.

## How To View The Demo

Open the dashboard in your browser:

```text
http://localhost:8501
```

The dashboard uses a sample video and processes it with computer vision. In a live deployment, the same analytics pipeline can connect directly to CCTV or IP camera streams.

## What The Demo Shows

### 1. People Detection And Tracking

The system detects people in the video using a YOLO computer vision model.

Each detected person receives a unique tracking ID, shown on the annotated video. This helps the system follow movement paths and avoid counting the same person repeatedly while they remain in the scene.

In this demo run:

- Unique people tracked: `125`
- Maximum visible crowd density: `13`
- Average visible crowd density: `8.34`

### 2. Entry And Exit Counting

The right-side door is configured as the entry/exit point.

The system watches for people crossing the door line:

- A person moving from the door side into the space is counted as an entry.
- A person moving from inside toward the door side is counted as an exit.
- Each tracked ID is counted once per direction, reducing duplicate counts.

In this demo run:

- Entries detected: `7`
- Exits detected: `4`

### 3. Zones Inside The Space

The video is divided into business-relevant zones:

- Door Area
- Front Traffic Lane
- Central Browsing Zone
- Left Product Zone
- Queue / Service Zone

These zones help answer practical questions such as:

- Which areas receive the most foot traffic?
- Where do people spend the most time?
- Are queues forming near service counters?
- Are customers engaging with specific product areas?

### 4. Movement Heatmap

The heatmap shows high-traffic areas based on where people moved in the video.

Warmer colors indicate more movement or repeated presence. This can help identify:

- Popular walkways
- Congested areas
- Underused store sections
- Better placement opportunities for products, signage, or staff

### 5. Dwell Time Analytics

Dwell time measures how long tracked people remain inside each zone.

This is useful for retail and facility teams because it can show:

- Product areas that attract attention
- Zones where people pause or wait
- Queue behavior
- Potential bottlenecks

### 6. Density Alerts

The system monitors how many people are visible at the same time.

If crowd density crosses a configured threshold, the system can trigger an alert. In production, alerts can be connected to:

- Store manager dashboards
- Security teams
- Email/SMS/WhatsApp notifications
- Operations control rooms

In this demo, the density alert threshold is set to `8` visible people.

## Dashboard Sections

### Summary Cards

At the top of the dashboard, the cards show:

- Unique people
- Entries
- Exits
- Maximum density
- Average density
- Number of alert frames

### Annotated Video

The video shows:

- Person bounding boxes
- Unique tracking IDs
- Movement trails
- Entry/exit door line
- Configured zones
- Live count overlay

### Heatmap

The heatmap provides a visual summary of traffic concentration across the scene.

### Foot Traffic Over Time

This chart shows how crowd density changes throughout the video.

It helps identify busy periods and moments where staffing or operational attention may be needed.

### Movement Scatter Map

This chart plots tracked movement points by person ID.

It helps visualize how people move through the space and which routes are most commonly used.

### Zone Dwell Time

This section ranks zones by total time spent there.

It helps identify high-engagement areas, waiting areas, and possible congestion points.

### Entry / Exit Events

This table lists detected crossing events with:

- Time
- Frame
- Person ID
- Event type

## Business Value

This analytics system can help teams:

- Measure customer footfall automatically
- Understand customer journeys inside a location
- Detect crowded or underused areas
- Improve store layout and staffing
- Monitor queues and service pressure
- Identify high-interest product zones
- Send density or intrusion alerts
- Build historical reports across multiple branches

## Production Deployment

For live CCTV deployment, the demo can be extended to support:

- RTSP/IP camera feeds
- Multiple cameras and locations
- Real-time dashboards
- Long-term data storage
- Identity re-identification across camera gaps
- Custom zone drawing per location
- Role-based access for managers and security teams
- Alert integrations

## Important Note

This is a demo built from one sample video. The numbers are meant to demonstrate the capability and workflow.

For production accuracy, the system should be calibrated for each camera angle, lighting condition, door position, and site layout.


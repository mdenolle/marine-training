// Ski days from Strava (Dec 2025 onward). One point per day at the ski area, not a full track.
// t: "downhill" (resort), "uphill" (backcountry / skinning), "xc" (classic or skate)
// vert: metres of elevation gain, straight from Strava. On "uphill" and "xc" days that is climbing
// under her own power; on "downhill" days it is lift-served, so the map labels the two differently.
const SKI=[
 {d:"2025-12-30",t:"downhill",km:21.2,vert:2401,name:"Total fun skiing with Alex",p:[47.401,-121.408],area:"Summit Central"},
 {d:"2026-01-07",t:"uphill",km:6.1,vert:477,name:"Afternoon skin",p:[47.391,-121.397],area:"Summit East (Hyak)"},
 {d:"2026-01-18",t:"xc",km:9.8,vert:69,name:"So fun to ski with Alex",p:[47.390,-121.392],area:"Hyak Nordic"},
 {d:"2026-01-20",t:"xc",km:22.9,vert:133,name:"Morning skating",p:[47.390,-121.392],area:"Hyak Nordic"},
 {d:"2026-01-24",t:"xc",km:28.2,vert:173,name:"Morning ski",p:[47.390,-121.392],area:"Hyak Nordic"},
 {d:"2026-02-12",t:"uphill",km:8.1,vert:815,name:"Ski bus adventures",p:[47.424,-121.417],area:"Summit West"},
 {d:"2026-02-22",t:"downhill",km:11.4,vert:1380,name:"Alpy skiing with bigger kids",p:[47.446,-121.428],area:"Alpental"},
 {d:"2026-03-01",t:"uphill",km:4.9,vert:458,name:"Morning laps at Hyak",p:[47.390,-121.397],area:"Summit East (Hyak)"},
 {d:"2026-03-01",t:"uphill",km:3.3,vert:321,name:"Afternoon Silver Fir laps",p:[47.401,-121.407],area:"Summit Central (Silver Fir)"},
 {d:"2026-03-15",t:"downhill",km:8.0,vert:580,name:"Girls day!",p:[47.423,-121.423],area:"Summit West"},
 {d:"2026-04-05",t:"downhill",km:11.6,vert:1511,name:"Afternoon ski",p:[47.443,-121.434],area:"Alpental"},
 {d:"2026-04-12",t:"downhill",km:5.3,vert:398,name:"Afternoon downhill with Harry Potter",p:[47.434,-121.435],area:"Alpental"},
 {d:"2026-12-21",t:"downhill",km:11.2,vert:963,name:"Skiing with the girls",p:[38.800,-120.081],area:"Sierra-at-Tahoe"},
 {d:"2026-12-21",t:"downhill",km:9.8,vert:965,name:"Afternoon at Sierra at Tahoe",p:[38.796,-120.063],area:"Sierra-at-Tahoe"},
 {d:"2026-12-22",t:"downhill",km:12.9,vert:1403,name:"Morning ski",p:[38.795,-120.081],area:"Sierra-at-Tahoe"},
 {d:"2026-12-22",t:"downhill",km:11.3,vert:963,name:"Family skiing",p:[38.801,-120.079],area:"Sierra-at-Tahoe"},
 {d:"2026-12-23",t:"uphill",km:4.4,vert:530,name:"Waterhouse 2026!",p:[38.796,-119.976],area:"Waterhouse Peak (Luther Pass, Tahoe)"},
 {d:"2026-12-25",t:"uphill",km:3.6,vert:149,name:"Christmas skin",p:[38.855,-120.037],area:"Echo Summit area (Highway 50, Tahoe)"},
 {d:"2026-12-27",t:"xc",km:8.9,vert:70,name:"First day back XCS",p:[47.307,-121.319],area:"Cabin Creek (I-90, Easton)"},
 {d:"2026-12-28",t:"downhill",km:8.1,vert:776,name:"Family skiing",p:[47.419,-121.420],area:"Summit West"},
 {d:"2026-12-28",t:"downhill",km:13.8,vert:1313,name:"Family skiing",p:[47.416,-121.424],area:"Summit West"},
 {d:"2026-12-30",t:"downhill",km:23.3,vert:3007,name:"Skiing with Alex",p:[47.439,-121.432],area:"Alpental"},
];

// Illness, injury and workload log, shown on training.html.
// Add one line per event, newest last. Fields:
//   d: date (YYYY-MM-DD); to: last day, optional
//   type: "illness" | "injury" | "workload" | "note"
//   level: 1 (minor) to 5 (stopped training)
//   text: short description
const LOG=[
  // {d:"2027-01-05", to:"2027-01-08", type:"illness", level:3, text:"Cold from the kids; skipped Thursday hills"},
  // {d:"2027-01-12", type:"workload", level:4, text:"Proposal deadline week, little sleep"},
  // {d:"2027-01-20", type:"injury", level:2, text:"Left Achilles tight after long run, 2/10"},
];

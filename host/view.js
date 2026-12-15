"use strict";

const data = /* REPORT_DATA */ null;
const $ = id => document.getElementById(id),
  ns = "http://www.w3.org/2000/svg";
const colors = ["#3d7970", "#a5b7e4", "#d7a162", "#789baa"],
  stages = ["sample", "send", "receive", "reply", "use"];
const fmt = x => x == null ? "—" : x >= 1000 ? (x / 1000).toFixed(2) + " ms" : x.toFixed(1) + " µs";
const hidden = r => r.verdict === "Stale" && r.rpc_verdict === "Fresh";
const perPage = 8;
let filtered = data.rows,
  selected = firstReusedMiss() || data.rows.find(hidden) || data.rows[0],
  page = 0;
function firstReusedMiss() {
  const seen = new Set();
  for (const row of data.rows) {
    const origin = row.evidence.sample[0]?.line;
    if (origin && seen.has(origin) && hidden(row)) return row;
    seen.add(origin);
  }
}
function focusRequest(row) {
  const limit = row.budget_us ?? data.budget_us;
  const labels = {sample:"Acquired", published:"Published", send:"Sent", receive:"Received", reply:"Replied", returned:"Returned", use:"Consumed"};
  put("focusid", "STREAM " + row.stream + "  /  REQUEST " + row.request + "  /  SAMPLE " + (row.sample ?? "—"));
  put("finding", hidden(row) ? "Timely reply. Stale sample." : row.verdict === "Stale" ? "Freshness budget exceeded." : row.verdict === "Fresh" ? "Sample within budget." : "Insufficient timing evidence.");
  const ms = value => value == null ? "Unknown" : (value / 1000).toFixed(3) + " ms";
  put("focusage",ms(row.age_us)); put("focusrpc",ms(row.rpc_us)); put("limit","Budget  " + fmt(limit));
  const cause = row.phases_us ? "At send, sample " + row.sample + " was already " + ms(row.phases_us[0]) + " old." : row.notes.join(". ");
  let diagnosis = cause;
  if (row.verdict === "Stale" && row.phases_us) {
    const ordered = Object.keys(labels).filter(k => row.evidence[k]?.length === 1);
    const origin = BigInt(row.evidence.sample[0].tick);
    const late = ordered.findIndex(k => (BigInt(row.evidence[k][0].tick)-origin)*1000000n > BigInt(limit)*BigInt(data.frequency));
    if (late > 0) diagnosis += " The first over-budget marker is " + labels[ordered[late]].toLowerCase() + " (line " + row.evidence[ordered[late]][0].line + ").";
  }
  put("cause",diagnosis);
  const track=$("track"), list=$("marks");
  track.replaceChildren(); list.replaceChildren();
  const start=row.evidence.sample;
  if (row.verdict==="Unknown" || start.length!==1) {
    list.append(element("p","A reliable acquisition-to-use timeline requires consistent endpoints."));
    return;
  }
  const end=Math.max(limit,row.age_us)*1.09;
  const pin=(t,klass,title)=>{
    const dot=element("i","");
    dot.className=klass; dot.title=title; dot.style.left=(100*t/end)+"%";track.append(dot);
  };
  pin(limit,"deadline","Freshness deadline · "+fmt(limit));
  for(const [key,label] of Object.entries(labels)) {
    const entry=row.evidence[key]?.[0];
    if(!entry) continue;
    const t=Number(BigInt(entry.tick)-BigInt(start[0].tick))*1000000/data.frequency;
    pin(t,key==="use"?"consumed":"event",label+" · "+fmt(t));
    const cell=element("div","");
    cell.append(element("small",label),element("b",ms(t)));
    cell.title="Source line "+entry.line;
    list.append(cell);
  }
}
function put(id, text) {
  $(id).textContent = text;
}
function element(tag, text) {
  const n = document.createElement(tag);
  n.textContent = text;
  return n;
}
function svg(tag, attrs, text) {
  const n = document.createElementNS(ns, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (text !== undefined) n.textContent = text;
  $("plot").append(n);
  return n;
}
function inspect(row) {
  selected = row;
  focusRequest(row);
  put("detailtitle", "Stream " + row.stream + " / request " + row.request);
  put("detailage", fmt(row.age_us));
  put("sampleid", "Sample " + (row.sample ?? "unknown") + " · " + row.verdict + " at a " + fmt(data.budget_us) + " budget");
  $("phases").replaceChildren();
  $("bar").replaceChildren();
  $("bar").hidden = !row.phases_us;
  if (row.phases_us) row.phases_us.forEach((v, i) => {
    const segment = element("span", "");
    segment.style.width = 100 * v / (row.age_us || 1) + "%";
    segment.style.background = colors[i];
    $("bar").append(segment);
    const line = element("div", "");
    line.className = "phase";
    const swatch = element("i", "");
    swatch.style.background = colors[i];
    line.append(swatch, element("span", data.phases[i]), element("b", fmt(v)));
    $("phases").append(line);
  });
  let msg = row.notes.join(". ");
  if (!msg && hidden(row)) msg = "The reply took " + fmt(row.rpc_us) + ". The sample was already " + fmt(row.phases_us[0]) + " old at send.";
  if (!msg) msg = "The largest measured interval was " + row.largest_phase.toLowerCase() + ".";
  put("explain", msg);
  const evidence = Object.keys(row.evidence).map(s => s.padEnd(8) + " " + (row.evidence[s].map(m => "line " + m.line + " · tick " + m.tick + (m.cpu === null ? "" : " · CPU " + m.cpu)).join(", ") || "missing"));
  if(row.intervals_us) for (const [name,value] of Object.entries(row.intervals_us)) evidence.push(name+" interval  "+fmt(value));
  if(row.file_order_differs) evidence.push("Timestamp order differs from file order.");
  const kernel = row.kernel_context;
  if (kernel) {
    evidence.push("", "Client PID " + kernel.pid + " / TID " + kernel.tid + " · bound at line " + kernel.binding_line);
    evidence.push(kernel.count + " kernel transitions in the RPC window");
    for (const event of kernel.events) evidence.push(event.state + "  +" + fmt(event.offset_us) + " · CPU " + event.cpu + " · line " + event.line);
    for (let i=1; i<kernel.events.length; i++) {
      const a=kernel.events[i-1], b=kernel.events[i];
      if(a.state==="THREADY" && b.state==="THRUNNING") evidence.push("Observed ready-to-running interval  "+fmt(b.offset_us-a.offset_us)+" · lines "+a.line+"–"+b.line);
    }
    if (kernel.count > kernel.events.length) evidence.push("First " + kernel.events.length + " shown");
  }
  put("evidence", evidence.join("\n"));
}
function table() {
  const start = page * perPage,
    slice = filtered.slice(start, start + perPage),
    body = $("ledger");
  body.replaceChildren();
  for (const row of slice) {
    const tr = element("tr", "");
    if (row === selected) tr.className = "active";
    const cell = element("td", ""),
      b = element("button", row.stream + " / " + row.request);
    b.onclick = () => {
      inspect(row);
      table();
      chart();
    };
    cell.append(b);
    const status = element("td", ""),
      badge = element("span", row.verdict);
    badge.className = "pill " + row.verdict.toLowerCase();
    status.append(badge);
    tr.append(cell, element("td", fmt(row.age_us)), element("td", fmt(row.rpc_us)), status);
    body.append(tr);
  }
  $("prev").disabled = page === 0;
  $("next").disabled = start + perPage >= filtered.length;
  $("empty").hidden = !!slice.length;
  put("range", filtered.length ? start + 1 + "–" + Math.min(start + perPage, filtered.length) + " of " + filtered.length : "0 results");
}
function chart() {
  const p = $("plot");
  p.replaceChildren();
  const group = filtered.slice(page * perPage, page * perPage + perPage);
  put("chartdesc", "Current ledger page · budget " + fmt(data.budget_us));
  if (!group.length) {
    svg("text", {
      x: 50,
      y: 70
    }, "No matching requests");
    return;
  }
  const peak = Math.max(data.budget_us, ...group.map(r => Math.max(r.age_us || 0, r.rpc_us || 0))) * 1.12;
  const x = i => 70 + (i + .5) * 900 / group.length,
    y = t => 134 - 116 * t / peak;
  for (const fraction of [0, .5, 1]) {
    const py = y(peak * fraction);
    svg("line", {
      x1: 64,
      x2: 982,
      y1: py,
      y2: py,
      class: "grid"
    });
    svg("text", {
      x: 57,
      y: py + 4,
      "text-anchor": "end"
    }, fmt(peak * fraction));
  }
  svg("line", {
    x1: 64,
    x2: 982,
    y1: y(data.budget_us),
    y2: y(data.budget_us),
    stroke: "#eceddf",
    "stroke-dasharray": "5 5"
  });
  group.forEach((r, i) => {
    const px = x(i);
    if (r === selected) svg("rect", {
      x: px - 21,
      y: 9,
      width: 42,
      height: 128,
      rx: 5,
      fill: "#ffffff",
      "fill-opacity": .07
    });
    for (const [v, dx, col] of [[r.age_us, -5, "#a7edbb"], [r.rpc_us, 5, "#ffaf82"]]) if (v !== null) {
      svg("line", {
        x1: px + dx,
        x2: px + dx,
        y1: y(0),
        y2: y(v),
        stroke: col,
        "stroke-width": 5
      });
      svg("circle", {
        cx: px + dx,
        cy: y(v),
        r: 4,
        fill: col
      });
    }
    svg("text", {
      x: px,
      y: 156,
      "text-anchor": "middle"
    }, r.stream + "/" + r.request);
    const hit = svg("rect", {
      x: px - 24,
      y: 7,
      width: 48,
      height: 133,
      class: "hit"
    });
    hit.onclick = () => {
      inspect(r);
      table();
      chart();
    };
  });
}
function changePage(n) {
  page = n;
  const r = filtered[page * perPage];
  if (r) inspect(r);
  table();
  chart();
}
$("filter").onchange = () => {
  const f = $("filter").value;
  filtered = data.rows.filter(r => f === "All requests" || (f === "Hidden misses" ? hidden(r) : f === "Incomplete evidence" ? !r.phases_us : r.verdict === f));
  $("inspector").hidden = !filtered.length;
  $("focus").hidden = !filtered.length;
  changePage(0);
};
$("prev").onclick = () => changePage(page - 1);
$("next").onclick = () => changePage(page + 1);
$("download").onclick = () => {
  const blob = new Blob([JSON.stringify(data, null, 2)], {
    type: "application/json"
  });
  const url = URL.createObjectURL(blob);
  const a = element("a", "");
  a.href = url;
  a.download = "agescope-decisions.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
put("provenance", data.source + " · " + data.summary.requests + " planned requests");
put("hidden", data.summary.hidden);
put("stale", data.summary.stale + " / " + data.summary.requests);
put("tail", fmt(data.summary.p99_us));
put("unknown", data.summary.unknown);
put("digest", "Input SHA-256 " + data.input_sha256 + " · " + data.lines + " lines · gate " + data.gate);
if (data.issues.length || data.summary.incomplete) {
  $("warning").hidden = false;
  put("warning", [...data.issues, data.summary.incomplete + " requests with incomplete phase evidence"].join(" · "));
}
page = Math.floor(data.rows.indexOf(selected) / perPage);
inspect(selected);
table();
chart();

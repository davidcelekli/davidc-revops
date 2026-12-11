/* revops-dashboards runtime: draws every widget with d3 v7 from the JSON block #dash-data.
   No network and no HTML strings: every label from the data is set with textContent.
   The pure functions at the top mirror scripts/fmt.py and scripts/build_dashboard.py and are
   exported for node when this file is loaded as a module (the tests run them on the same cases). */
(function (root) {
  "use strict";

  // ---------- formatter: the numeral-style subset (see references/method.md) ----------
  var PATTERN = /^(\()?(\+)?([$€£])?0(,0)?(?:\.(0*)(?:\[(0+)\])?|\[\.\](0+))?( ?a)?([%x])?(\))?$/;
  var UNITS = [[1e12, "t"], [1e9, "b"], [1e6, "m"], [1e3, "k"]];
  var specCache = {};

  function parseFormat(p) {
    if (p === null || p === undefined || p === "") return null;
    if (Object.prototype.hasOwnProperty.call(specCache, p)) return specCache[p];
    var m = PATTERN.exec(p);
    if (!m || !!m[1] !== !!m[10]) throw new Error('format "' + p + '" is outside the supported subset');
    var fixed = m[5] || "", extra = m[6] || "", opt = m[7] || "";
    if (m[5] !== undefined && fixed === "" && !extra) throw new Error('format "' + p + '" has a decimal point with no digits');
    if (fixed.length + extra.length + opt.length > 10) throw new Error('format "' + p + '" asks for more than 10 decimals');
    var spec = {
      parens: !!m[1], plus: !!m[2], cur: m[3] || "", thousands: !!m[4],
      minDec: opt ? 0 : fixed.length, maxDec: fixed.length + extra.length + opt.length,
      allOrNone: !!opt, abbr: m[8] || "", suffix: m[9] || ""
    };
    specCache[p] = spec;
    return spec;
  }

  function group3(s) {
    var out = [];
    while (s.length > 3) { out.unshift(s.slice(-3)); s = s.slice(0, -3); }
    out.unshift(s);
    return out.join(",");
  }

  function fmt(value, pattern) {
    var spec = parseFormat(pattern);
    if (value === null || value === undefined) return "";
    if (typeof value === "boolean") return String(value);
    if (typeof value === "string") return value;
    var x = Number(value);
    if (!isFinite(x)) return "";
    if (!spec) return String(x);
    var ax = Math.abs(x), unit = "";
    if (spec.abbr) {
      for (var i = 0; i < UNITS.length; i++) {
        if (ax >= UNITS[i][0]) { ax = ax / UNITS[i][0]; unit = UNITS[i][1]; break; }
      }
      if (unit !== "t" && Number(ax.toFixed(spec.maxDec)) >= 1000) {
        var order = ["k", "m", "b", "t"];
        unit = unit ? order[order.indexOf(unit) + 1] : "k";
        ax = ax / 1000;
      }
      unit = (spec.abbr.charAt(0) === " " ? " " : "") + unit;
    }
    var t = ax.toFixed(spec.maxDec);
    var rounded = Number(t);
    var parts = t.split("."), ip = parts[0], fp = parts[1] || "";
    if (spec.allOrNone) { if (/^0*$/.test(fp)) fp = ""; }
    else { while (fp.length > spec.minDec && fp.charAt(fp.length - 1) === "0") fp = fp.slice(0, -1); }
    if (spec.thousands) ip = group3(ip);
    var body = spec.cur + ip + (fp ? "." + fp : "") + unit + spec.suffix;
    if (x < 0 && rounded !== 0) return spec.parens ? "(" + body + ")" : "-" + body;
    return spec.plus && rounded !== 0 ? "+" + body : body;
  }

  // compact tick format; given the ticks, add optional decimals until every label reads back as its tick
  var ABBR = { k: 1e3, m: 1e6, b: 1e9, t: 1e12 };
  function readsBack(label, value) {
    var body = label.replace("(", "-").replace(/[^0-9.kmbt-]/g, "");
    var mult = ABBR[body.slice(-1)] || 1;
    var got = parseFloat(body.replace(/[kmbt]+$/, "")) * mult;
    return isFinite(got) && Math.abs(got - value) <= 1e-9 * Math.max(1, Math.abs(value));
  }
  function axisFormat(pattern, maxAbs, ticks) {
    var s = parseFormat(pattern) || { cur: "", suffix: "", plus: false };
    var pre = (s.plus ? "+" : "") + s.cur;
    var bodies = maxAbs >= 10000 ? ["0a", "0[.]0a", "0[.]00a"] : maxAbs >= 10 ? ["0,0", "0,0[.]0", "0,0[.]00"] : ["0[.]0", "0[.]00", "0[.]000"];
    var cands = bodies.map(function (b) { return pre + b + s.suffix; });
    if (!ticks || !ticks.length) return cands[0];
    for (var i = 0; i < cands.length; i++) {
      var c = cands[i];
      if (ticks.every(function (t) { return readsBack(fmt(t, c), t); })) return c;
    }
    return cands[cands.length - 1];
  }

  function signed(p) { return !p ? "+0,0" : (p.charAt(0) === "+" || p.charAt(0) === "(" ? p : "+" + p); }

  // ---------- data: the same merge rules as regroup()/final() in build_dashboard.py ----------
  function unpack(data) {
    var cols = data.cols;
    return data.rows.map(function (r) {
      var o = {};
      for (var i = 0; i < cols.length; i++) o[cols[i]] = r[i];
      return o;
    });
  }

  function regroup(rows, keys, measures, how) {
    var groups = new Map();
    rows.forEach(function (r) {
      var k = JSON.stringify(keys.map(function (c) { return r[c] === undefined ? null : r[c]; }));
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(r);
    });
    var out = [];
    groups.forEach(function (rs) {
      var rec = {};
      keys.forEach(function (c) { rec[c] = rs[0][c] === undefined ? null : rs[0][c]; });
      rec.__n = rs.reduce(function (a, r) { return a + (r.__n === undefined ? 1 : r.__n); }, 0);
      measures.forEach(function (m) {
        var vals = rs.filter(function (r) {
          var n = r[m + "#n"] === undefined ? 1 : r[m + "#n"];
          return r[m] !== null && r[m] !== undefined && n > 0;
        });
        rec[m + "#n"] = vals.reduce(function (a, r) { return a + (r[m + "#n"] === undefined ? 1 : r[m + "#n"]); }, 0);
        if (!vals.length) { rec[m] = null; rec[m + "#i"] = null; }
        else if (how === "sum" || how === "mean" || how === "count") rec[m] = fsum(vals.map(function (r) { return r[m]; }));
        else if (how === "min") rec[m] = Math.min.apply(null, vals.map(function (r) { return r[m]; }));
        else if (how === "max") rec[m] = Math.max.apply(null, vals.map(function (r) { return r[m]; }));
        else {
          var pick = vals.reduce(function (a, r) {
            var ai = a[m + "#i"] || 0, ri = r[m + "#i"] || 0;
            return how === "first" ? (ri < ai ? r : a) : (ri > ai ? r : a);
          });
          rec[m] = pick[m]; rec[m + "#i"] = pick[m + "#i"] || 0;
        }
      });
      out.push(rec);
    });
    return out;
  }

  function fsum(xs) {  // Neumaier summation, close to Python's math.fsum
    var s = 0, c = 0;
    for (var i = 0; i < xs.length; i++) {
      var x = xs[i], t = s + x;
      c += Math.abs(s) >= Math.abs(x) ? (s - t) + x : (x - t) + s;
      s = t;
    }
    return s + c;
  }

  function finalValue(r, m, how) {
    if (how === "count") return r.__n;
    var v = r[m];
    if (v === null || v === undefined) return null;
    if (how === "mean") { var n = r[m + "#n"] === undefined ? 1 : r[m + "#n"]; return n ? v / n : null; }
    return v;
  }

  function aggregate(rows, keys, measures, how) {
    return regroup(rows, keys, measures, how).map(function (r) {
      measures.forEach(function (m) { r[m] = finalValue(r, m, how); });
      return r;
    });
  }

  // filter state: {"f:segment": "Startups", "f:close_date": {from: "2026-01-01", to: "2026-03-31"}}
  function applyFilters(w, rows, state) {
    var alias = (w.opts && w.opts.alias) || {};
    var active = Object.keys(state).filter(function (k) {
      var v = state[k];
      return v && (typeof v === "string" ? v !== "" : (v.from || v.to));
    });
    return rows.filter(function (r) {
      for (var i = 0; i < active.length; i++) {
        var k = active[i], col = alias[k] || k;
        if (!(col in r)) continue;
        var want = state[k], have = r[col];
        if (typeof want === "string") { if (String(have) !== want) return false; }
        else {
          if (have === null || have === undefined) return false;
          var h = String(have);
          var from = want.from ? want.from.slice(0, h.length === 7 ? 7 : 10) : null;
          var to = want.to ? want.to.slice(0, h.length === 7 ? 7 : 10) : null;
          if ((from && h < from) || (to && h > to)) return false;
        }
      }
      return true;
    });
  }

  function filterApplies(w, key) {
    var alias = (w.opts && w.opts.alias) || {};
    return w.data.cols.indexOf(key) >= 0 || !!alias[key];
  }

  function binIndex(v, edges) {
    if (v === null || v === undefined || v < edges[0] || v > edges[edges.length - 1]) return null;
    for (var k = 0; k < edges.length - 1; k++) {
      if (v < edges[k + 1] || k === edges.length - 2) return k;
    }
    return null;
  }

  function measureCols(w) {
    return w.data.cols.filter(function (c) {
      return c !== "category" && c !== "__n" && c.indexOf("f:") !== 0 && c.indexOf("#") < 0;
    });
  }

  // rows for the table view: mirrors display_rows() in build_dashboard.py
  // ---------- rates: n and a 95% interval (mirrors wilson()/rate_interval() in build_dashboard.py) ----------
  var Z95 = 1.959964;
  function wilson(p, n) {
    p = Math.min(1, Math.max(0, p));
    var z = Z95, d = 1 + z * z / n, c = (p + z * z / (2 * n)) / d;
    var h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d;
    return [Math.max(0, c - h), Math.min(1, c + h)];
  }
  function rateMeasures(w) {
    return ["y"].concat(["low", "high"].filter(function (m) { return w.data.cols.indexOf(m) >= 0; }));
  }
  function rateInterval(r, o) {
    var ro = o.rate, n = ro.weighted ? r["y#n"] : null;
    if (r.y === null || r.y === undefined) return [null, null, n];
    if ((r.__n || 1) > 1) {
      if (!n) return [null, null, n];
      var ci = wilson(r.y / ro.scale, n);
      return [ci[0] * ro.scale, ci[1] * ro.scale, n];
    }
    if (!ro.interval) return [null, null, n];
    return [r.low === undefined ? null : r.low, r.high === undefined ? null : r.high, n];
  }
  function ciText(lo, hi, pattern) {
    if (lo === null || lo === undefined || hi === null || hi === undefined) return "";
    var a = fmt(lo, pattern || "0,0[.]00");
    if (/%\s*$/.test(pattern || "")) a = a.replace(/%$/, "");
    return a + "\u2013" + fmt(hi, pattern || "0,0[.]00");
  }
  function rateFields(r, o, pattern) {
    var iv = rateInterval(r, o), n = iv[2];
    return { ci: ciText(iv[0], iv[1], pattern), lowv: iv[0], highv: iv[1], n: n,
      sample: n !== null && n !== undefined && n < o.rate.small ? "small sample" : "" };
  }
  // ---------- signal vs noise: XmR limits (mirrors scripts/xmr.py) ----------
  function xmr(values) {
    var v = values.map(Number), n = v.length;
    if (n < 8) return { mean: null, lo: null, hi: null, outside: [], run: [], verdict: "too few points", n: n };
    var mean = v.reduce(function (a, b) { return a + b; }, 0) / n, mr = 0;
    for (var i = 1; i < n; i++) mr += Math.abs(v[i] - v[i - 1]);
    mr /= n - 1;
    var lo = mean - 2.66 * mr, hi = mean + 2.66 * mr;
    var outside = [], run = [], start = 0;
    v.forEach(function (x, k) { if (x > hi || x < lo) outside.push(k); });
    var side = function (k) { return (v[k] > mean ? 1 : 0) - (v[k] < mean ? 1 : 0); };
    for (var j = 1; j <= n; j++) {
      if (j === n || side(j) !== side(start) || side(j) === 0) {
        if (side(start) !== 0 && j - start >= 8) for (var q = start; q < j; q++) run.push(q);
        start = j;
      }
    }
    return { mean: mean, lo: lo, hi: hi, outside: outside, run: run,
      verdict: outside.length || run.length ? "change" : "within normal variation", n: n };
  }

  // "62% (95% CI 51–72%, n=48)", plus ", small sample" under the threshold
  function rateText(w, r) {
    var v = r.y === null || r.y === undefined ? "no value" : fmt(r.y, w.format);
    var bits = [];
    if (r.ci) bits.push("95% CI " + r.ci);
    if (r.n !== null && r.n !== undefined) bits.push("n=" + fmt(r.n, "0,0"));
    if (r.sample) bits.push(r.sample);
    return v + (bits.length ? " (" + bits.join(", ") + ")" : "");
  }

  function tableRows(w, rows) {
    var t = w.type, o = w.opts || {};
    if (["line", "area", "column", "stacked_column", "grouped_bar", "hbar", "waterfall"].indexOf(t) >= 0) {
      var g = aggregate(rows, ["x", "series"], rateMeasures(w), o.agg || "sum");
      var byx = new Map();
      (o.xOrder || []).forEach(function (x) { byx.set(x, { x: x }); });
      g.forEach(function (r) {
        if (!byx.has(r.x)) byx.set(r.x, { x: r.x });
        var rec = byx.get(r.x);
        rec["y" + (w.series && w.series.length ? ":" + r.series : "")] = r.y;
        if (o.rate) Object.assign(rec, rateFields(r, o, w.format));
      });
      var present = new Set(g.map(function (r) { return r.x; }));
      var out = Array.from(byx.values()).filter(function (r) { return present.has(r.x); });
      if (t === "waterfall") {
        var run = 0, totals = o.totals || [];
        out.forEach(function (r) {
          var v = r.y || 0;
          run = totals.indexOf(r.x) >= 0 ? v : run + v;
          r.running = run;
        });
      }
      return out;
    }
    if (t === "scatter" || t === "table") return rows;
    if (t === "histogram") {
      var edges = o.edges, counts = edges.slice(1).map(function () { return 0; });
      rows.forEach(function (r) {
        var k = binIndex(r.value, edges);
        if (k !== null) counts[k] += r.__n === undefined ? 1 : r.__n;
      });
      return counts.map(function (c, k) {
        return { bin: fmt(edges[k], "0,0[.]00") + "–" + fmt(edges[k + 1], "0,0[.]00"), count: c, x0: edges[k], x1: edges[k + 1] };
      });
    }
    if (t === "funnel") {
      var gm = new Map();
      aggregate(rows, ["step"], ["value"], "sum").forEach(function (r) { gm.set(r.step, r.value); });
      var res = [], first = null, prev = null;
      o.order.forEach(function (s) {
        if (!gm.has(s) || gm.get(s) === null) return;
        var v = gm.get(s);
        first = first === null ? v : first;
        res.push({ step: s, value: v, pctFirst: first ? v / first * 100 : null, pctPrev: prev ? v / prev * 100 : 100 });
        prev = v;
      });
      return res;
    }
    if (t === "cohort") {
      var cm = new Map();
      o.cohorts.forEach(function (c) { cm.set(c, { cohort: c }); });
      aggregate(rows, ["cohort", "period"], ["value", "total"], "sum").forEach(function (r) {
        var v = r.value;
        if (o.rate) v = r.total ? r.value / r.total * 100 : null;
        if (cm.has(r.cohort)) cm.get(r.cohort)["p:" + r.period] = v;
      });
      var seen = new Set(rows.map(function (r) { return r.cohort; }));
      return Array.from(cm.values()).filter(function (r) { return seen.has(r.cohort); });
    }
    if (t === "counter" || t === "bullet" || t === "range") {
      var names = measureCols(w);
      var keys = t === "counter" ? [] : ["category"];
      var ga = aggregate(rows, keys, names, o.agg || "sum");
      if (t !== "counter") {
        var idx = new Map(ga.map(function (r) { return [r.category, r]; }));
        ga = o.order.filter(function (c) { return idx.has(c); }).map(function (c) { return idx.get(c); });
      }
      ga.forEach(function (r) {
        if (r.target !== null && r.target !== undefined && r.value !== null && r.value !== undefined) r.delta = r.value - r.target;
      });
      if (t === "counter" && !rows.length) return [];
      return ga;
    }
    return rows;
  }

  function cellValue(col, row) {
    if (col.key === "y" && col.series !== undefined) return row["y:" + col.series];
    if (col.key === "p") return row["p:" + col.period];
    return row[col.key];
  }

  function cellText(col, row) {
    var v = cellValue(col, row);
    if (v === null || v === undefined || v === "") return "";
    if (col.num && typeof v === "number") return fmt(v, col.format || "0,0[.]00");
    return String(v);
  }

  // a category label in at most two lines of maxPx each: break at spaces, then cut the last line with "…"
  function wrapLabel(text, maxPx, px) {
    var per = Math.max(3, Math.floor(maxPx / ((px || 12) * 0.58)));
    var cut = function (s) { return s.length > per ? s.slice(0, per - 1) + "…" : s; };
    var words = String(text).split(/\s+/).filter(Boolean);
    if (String(text).length <= per || words.length < 2) return [cut(String(text))];
    var first = words.shift();
    while (words.length && (first + " " + words[0]).length <= per) first += " " + words.shift();
    if (first.length > per) return [cut(first + " " + words.join(" "))];
    return words.length ? [first, cut(words.join(" "))] : [first];
  }

  // spans [x0, x1]; labels are placed in priority order (highest first, else left to right) and one that
  // would come within gap px of a placed label is dropped
  function keepLabels(spans, gap, priority) {
    var order = spans.map(function (s, i) { return i; });
    if (priority) order.sort(function (a, b) { return priority[b] - priority[a] || a - b; });
    var placed = [], keep = spans.map(function () { return false; });
    order.forEach(function (i) {
      var s = spans[i], g = gap || 0;
      if (placed.every(function (p) { return s[1] + g <= p[0] || s[0] >= p[1] + g; })) { placed.push(s); keep[i] = true; }
    });
    return keep;
  }

  // a series keeps its page-wide colour even when a filter leaves it alone in the chart
  function seriesFill(w, s) { return w.series && w.series.length ? colorOf(w, s) : "var(--s1)"; }

  // ---------- linked sections ----------
  // the entity a chart point stands for: its category (a bar, a step, a month); "R03 · total $1m" -> "R03"
  function entityOf(p) {
    if (!p) return null;
    if (p.entity !== undefined && p.entity !== null) return String(p.entity);
    return p.head === undefined || p.head === null ? null : String(p.head).split(" \u00b7 ")[0];
  }
  // rows that mention the entity in any column; a chart without it is left whole (and says so)
  function narrowRows(rows, entity) {
    if (entity === null || entity === undefined || entity === "") return { rows: rows, applied: true };
    var hit = rows.filter(function (r) {
      for (var k in r) if (Object.prototype.hasOwnProperty.call(r, k) && String(r[k]) === entity) return true;
      return false;
    });
    return hit.length ? { rows: hit, applied: true } : { rows: rows, applied: false };
  }

  // a journey milestone's hover: the gap since the previous milestone. The builder prepares it (and names both deals
  // when the gap runs between two, with the milestone's own per-deal gap); older specs fall back to the dates.
  function milestoneSince(ms, i) {
    var mm = ms[i], prev = i > 0 ? ms[i - 1] : null;
    var day = function (s) { return Date.parse(String(s).slice(0, 10) + "T00:00:00Z"); };
    var since = mm.since || (prev ? Math.round((day(mm.date) - day(prev.date)) / 86400000) + " days after " + prev.label.toLowerCase()
      : "the first milestone");
    return { since: since, dealGap: mm.deal_gap || null, deal: mm.deal || null };
  }

  // The ARR bridge's line for one period: the text Python wrote (it carries the NRR/GRR window), else built here.
  function periodSummary(mt, v, format) {
    if (mt.text) return mt.text;
    return v + ": NRR " + fmt(mt.nrr, "0[.]0%") + ", GRR " + fmt(mt.grr, "0[.]0%") + "; ARR went from " +
      fmt(mt.start, format || "$0,0") + " to " + fmt(mt.end, format || "$0,0") + ".";
  }

  var api = {
    entityOf: entityOf, narrowRows: narrowRows, milestoneSince: milestoneSince, periodSummary: periodSummary,
    fmt: fmt, parseFormat: parseFormat, axisFormat: axisFormat, regroup: regroup, aggregate: aggregate,
    finalValue: finalValue, applyFilters: applyFilters, tableRows: tableRows, cellText: cellText, unpack: unpack,
    binIndex: binIndex, wrapLabel: wrapLabel, keepLabels: keepLabels, seriesFill: seriesFill,
    wilson: wilson, rateText: rateText, xmr: xmr
  };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
  if (typeof document === "undefined") return;

  // ======================================================================================
  // Browser runtime
  // ======================================================================================
  var d3 = root.d3;
  var payload = JSON.parse(document.getElementById("dash-data").textContent);
  var state = {};
  var MOBILE = 800;
  var tip = document.querySelector(".tip");
  var widgetsById = {};
  var rendered = {};
  var sectionPick = {};  // section id -> the entity clicked in it

  function sectionOf(node) { return node && node.closest ? node.closest(".story") : null; }

  // hovering or focusing an entity in one chart lights it in every other chart of the same section
  function linkSection(fromPlot, entity) {
    var sec = sectionOf(fromPlot);
    if (!sec) return;
    sec.querySelectorAll(".w .plot svg").forEach(function (svg) {
      if (fromPlot.contains(svg)) return;
      // line and area charts have no per-entity mark: they move their crosshair to the same x instead
      if (svg.parentNode._link) svg.parentNode._link(entity);
      var s = d3.select(svg);
      s.selectAll(".mark.linked").classed("linked", false).classed("on", false);
      if (entity === null) { s.classed("dim", false); return; }
      var hit = s.selectAll(".mark").filter(function () { return this.getAttribute("data-entity") === entity; });
      s.classed("dim", !hit.empty());
      hit.classed("on", true).classed("linked", true);
    });
  }

  // clicking an entity (or Enter on it) narrows the whole section to it, with a chip to clear
  function pickInSection(fromPlot, entity) {
    var sec = sectionOf(fromPlot);
    if (!sec || sec.tagName === "DETAILS") return;
    sectionPick[sec.id] = sectionPick[sec.id] === entity ? null : entity;
    var chip = sec.querySelector(".chip");
    if (chip) {
      clear(chip);
      if (sectionPick[sec.id]) {
        chip.appendChild(el("span", null, "Showing: "));
        var b = el("button", { type: "button", "aria-label": "Clear " + entity + " and show everything" }, entity + " \u00d7");
        b.addEventListener("click", function () { pickInSection(fromPlot, sectionPick[sec.id]); });
        chip.appendChild(b);
        chip.hidden = false;
      } else chip.hidden = true;
    }
    sec.querySelectorAll(".w").forEach(function (card) { if (widgetsById[card.id]) renderWidget(widgetsById[card.id]); });
  }

  function el(tag, attrs, text) {
    var n = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      if (k === "class") n.className = attrs[k];
      else if (attrs[k] !== null && attrs[k] !== undefined) n.setAttribute(k, attrs[k]);
    });
    if (text !== undefined && text !== null) n.textContent = text;
    return n;
  }

  function clear(n) { while (n.firstChild) n.removeChild(n.firstChild); }

  function colorOf(w, name) {
    var c = w.colors ? w.colors[name] : undefined;
    if (c === "other") return "var(--other)";
    if (c === undefined) return "var(--s1)";
    return "var(--s" + c + ")";
  }

  function isMobile() { return window.innerWidth < MOBILE; }

  // ---------- tooltip ----------
  function showTip(head, rows, cx, cy) {
    clear(tip);
    if (head) tip.appendChild(el("div", { class: "t-head" }, head));
    rows.forEach(function (r) {
      var row = el("div", { class: "t-row" });
      var key = el("i");
      key.style.background = r.color || "transparent";
      row.appendChild(key);
      row.appendChild(el("b", null, r.value));
      row.appendChild(el("span", null, r.label || ""));
      tip.appendChild(row);
    });
    tip.hidden = false;
    var tw = tip.offsetWidth, th = tip.offsetHeight;
    var x = cx + 14, y = cy + 14;
    if (x + tw > window.innerWidth - 8) x = cx - tw - 14;
    if (y + th > window.innerHeight - 8) y = cy - th - 14;
    tip.style.left = Math.max(8, x) + "px";
    tip.style.top = Math.max(8, y) + "px";
  }
  function hideTip() { tip.hidden = true; }

  // Every chart registers its readable points; pointer and keyboard both read from this list.
  function interact(w, svg, points, opts) {
    opts = opts || {};
    var node = svg.node();
    var plot = node.parentNode;
    var live = plot.parentNode.querySelector(".sr-live");
    var active = -1;
    var cross = opts.crosshair ? svg.append("line").attr("class", "cross").attr("y1", opts.crosshair[0]).attr("y2", opts.crosshair[1]).style("display", "none") : null;
    plot.setAttribute("tabindex", "0");
    plot.setAttribute("role", "group");
    plot.setAttribute("aria-roledescription", "chart");
    plot.setAttribute("aria-label", w.title + ". Use the arrow keys to read each value; the Table button shows them all.");

    points.forEach(function (p) { if (p.mark && entityOf(p) !== null) p.mark.attr("data-entity", entityOf(p)); });
    plot._link = cross ? function (entity) {
      var p = entity === null ? null : points.filter(function (q) { return entityOf(q) === entity; })[0];
      if (p) cross.style("display", null).attr("x1", p.cx).attr("x2", p.cx).classed("linked", true);
      else cross.style("display", "none").classed("linked", false);
    } : null;
    function highlight(p) {
      svg.classed("dim", !!(p && p.mark));
      svg.selectAll(".mark.on").classed("on", false);
      if (p && p.mark) p.mark.classed("on", true);
      linkSection(plot, p ? entityOf(p) : null);
      if (cross) {
        if (p) cross.style("display", null).attr("x1", p.cx).attr("x2", p.cx);
        else cross.style("display", "none");
      }
    }
    function show(p, clientX, clientY) {
      highlight(p);
      showTip(p.head, p.rows, clientX, clientY);
      if (live) live.textContent = (p.head ? p.head + ": " : "") + p.rows.map(function (r) { return (r.label ? r.label + " " : "") + r.value; }).join(", ");
    }
    function find(mx, my) {
      var hit = null, best = Infinity;
      points.forEach(function (p) {
        if (mx >= p.x0 && mx <= p.x1 && my >= p.y0 && my <= p.y1) {
          var d = Math.abs(mx - p.cx) + (opts.nearest ? Math.abs(my - p.cy) : 0);
          if (d < best) { best = d; hit = p; }
        }
      });
      if (!hit && opts.nearest) {
        points.forEach(function (p) {
          var d = Math.hypot(mx - p.cx, my - p.cy);
          if (d < 24 && d < best) { best = d; hit = p; }
        });
      }
      return hit;
    }
    svg.on("pointermove", function (ev) {
      var m = d3.pointer(ev, node);
      var p = find(m[0], m[1]);
      if (p) { active = points.indexOf(p); show(p, ev.clientX, ev.clientY); }
      else { highlight(null); hideTip(); }
    });
    svg.on("pointerleave", function () { highlight(null); hideTip(); });
    svg.on("click", function (ev) {
      var m = d3.pointer(ev, node), p = find(m[0], m[1]);
      if (p && entityOf(p) !== null) pickInSection(plot, entityOf(p));
    });
    plot.onkeydown = function (ev) {
      if (!points.length) return;
      var k = ev.key;
      if (k === "ArrowRight" || k === "ArrowDown") active = (active + 1) % points.length;
      else if (k === "ArrowLeft" || k === "ArrowUp") active = (active - 1 + points.length) % points.length;
      else if (k === "Home") active = 0;
      else if (k === "End") active = points.length - 1;
      else if (k === "Escape") { highlight(null); hideTip(); return; }
      else if (k === "Enter" && active >= 0 && entityOf(points[active]) !== null) { ev.preventDefault(); pickInSection(plot, entityOf(points[active])); return; }
      else return;
      ev.preventDefault();
      var p = points[active];
      var box = node.getBoundingClientRect();
      var vb = node.viewBox.baseVal;
      var sx = vb && vb.width ? box.width / vb.width : 1, sy = vb && vb.height ? box.height / vb.height : 1;
      show(p, box.left + p.cx * sx, box.top + p.cy * sy);
    };
    plot.onblur = function () { highlight(null); hideTip(); };
  }

  // ---------- shared chart pieces ----------
  function frame(w, plot, margin) {
    var width = Math.max(200, plot.clientWidth), height = Math.max(120, plot.clientHeight);
    plot._drawn = plot.clientWidth + "x" + plot.clientHeight;  // the ResizeObserver redraws when this goes stale
    var svg = d3.select(plot).append("svg")
      .attr("viewBox", "0 0 " + width + " " + height)
      .attr("preserveAspectRatio", "xMinYMin meet")
      .attr("aria-hidden", "true")
      .attr("focusable", "false");
    var g = svg.append("g").attr("transform", "translate(" + margin.left + "," + margin.top + ")");
    return { svg: svg, g: g, W: width, H: height, w: width - margin.left - margin.right, h: height - margin.top - margin.bottom, m: margin };
  }

  function textWidth(s, px) { return String(s).length * (px || 12) * 0.58; }

  function truncate(s, maxPx, px) {
    s = String(s);
    var maxChars = Math.max(3, Math.floor(maxPx / ((px || 12) * 0.58)));
    return s.length > maxChars ? s.slice(0, maxChars - 1) + "…" : s;
  }

  // left-hand category label: one or two lines centred on y, full text in the hover title
  function catLabel(g, text, x, y, anchor, maxPx) {
    var lines = wrapLabel(text, maxPx);
    var t = g.append("text").attr("class", "lbl").attr("x", x).attr("y", y).attr("text-anchor", anchor);
    lines.forEach(function (ln, i) {
      t.append("tspan").attr("x", x).attr("dy", i === 0 ? (lines.length === 1 ? "0.32em" : "-0.28em") : "1.2em").text(ln);
    });
    t.append("title").text(text);
    return t;
  }
  // width for a left label column: fit the longest label up to 40% of the plot, wrapping beyond that
  function labelColumn(plot, labels) {
    var widest = d3.max(labels, function (s) { return textWidth(s); }) || 40;
    var w = Math.min(plot.clientWidth * 0.4, 16 + widest);
    var wraps = labels.some(function (s) { return wrapLabel(s, w - 12).length > 1; });
    return { w: w, wraps: wraps };
  }

  // ticks for an axis; a whole-number format gets whole-number ticks only (no "0.5 deals")
  function tickVals(scale, n, pattern) {
    var t = scale.ticks(n), spec = null;
    try { spec = parseFormat(pattern); } catch (e) { spec = null; }
    if (spec && spec.maxDec === 0 && !spec.abbr) t = t.filter(function (v) { return Math.abs(v - Math.round(v)) < 1e-9; });
    return t;
  }

  function yAxis(f, scale, w, pattern, ticks) {
    var dom = scale.domain();
    var maxAbs = Math.max(Math.abs(dom[0]), Math.abs(dom[dom.length - 1]));
    var tv = tickVals(scale, ticks || 5, pattern);
    var tf = axisFormat(pattern, maxAbs, tv);
    f.g.append("g").attr("class", "gridline").call(d3.axisLeft(scale).tickValues(tv).tickSize(-f.w).tickFormat(""));
    var ax = f.g.append("g").attr("class", "axis").call(d3.axisLeft(scale).tickValues(tv).tickSize(0).tickPadding(8).tickFormat(function (v) { return fmt(v, tf); }));
    ax.select(".domain").remove();
    return tf;
  }

  function xAxisTitle(f, text) {
    if (!text) return;
    f.g.append("text").attr("class", "axis-title").attr("x", f.w).attr("y", f.h + 34).attr("text-anchor", "end").text(text);
  }
  function yAxisTitle(f, text) {
    if (!text) return;
    f.g.append("text").attr("class", "axis-title").attr("x", -f.m.left + 4).attr("y", -f.m.top + 12).text(text);
  }

  // month-start ISO dates read as "Jan 2026", "Feb", ... (the year on the first tick and every January)
  var MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  function monthLabeller(values) {
    if (!values.length || !values.every(function (v) { return /^\d{4}-\d{2}-01$/.test(String(v)); })) return null;
    return function (v, i) {
      var mo = Number(String(v).slice(5, 7));
      return MONTHS[mo - 1] + (i === 0 || mo === 1 ? " " + String(v).slice(0, 4) : "");
    };
  }

  function categoryAxis(f, x, labels) {
    var bw = x.bandwidth ? x.step() : f.w / Math.max(1, labels.length);
    var ml = monthLabeller(labels);
    var shown = ml ? labels.map(ml) : labels;
    var maxW = d3.max(shown, function (l) { return textWidth(l); }) || 0;
    var every = Math.max(1, Math.ceil((maxW + 8) / Math.max(1, bw)));
    if (every > 1 && maxW > 90) every = Math.max(1, Math.ceil(90 / Math.max(1, bw)));
    var ax = f.g.append("g").attr("class", "axis").attr("transform", "translate(0," + f.h + ")")
      .call(d3.axisBottom(x).tickSize(0).tickPadding(8).tickFormat(function (d, i) {
        return i % every === 0 ? truncate(ml ? ml(d, i === 0 ? 0 : i) : d, every * bw - 4) : "";
      }));
    ax.select(".domain").attr("stroke", "var(--axis)");
    ax.selectAll(".tick").append("title").text(function (d) { return d; });
  }

  // a bar with a 4px rounded data end and a square baseline
  function barPath(x, y, w, h, r, end) {
    r = Math.max(0, Math.min(r, w / 2, h / 2));
    if (w <= 0 || h <= 0) return "";
    if (end === "top") return "M" + x + "," + (y + h) + "V" + (y + r) + "Q" + x + "," + y + " " + (x + r) + "," + y + "H" + (x + w - r) + "Q" + (x + w) + "," + y + " " + (x + w) + "," + (y + r) + "V" + (y + h) + "Z";
    if (end === "bottom") return "M" + x + "," + y + "V" + (y + h - r) + "Q" + x + "," + (y + h) + " " + (x + r) + "," + (y + h) + "H" + (x + w - r) + "Q" + (x + w) + "," + (y + h) + " " + (x + w) + "," + (y + h - r) + "V" + y + "Z";
    if (end === "right") return "M" + x + "," + y + "H" + (x + w - r) + "Q" + (x + w) + "," + y + " " + (x + w) + "," + (y + r) + "V" + (y + h - r) + "Q" + (x + w) + "," + (y + h) + " " + (x + w - r) + "," + (y + h) + "H" + x + "Z";
    if (end === "left") return "M" + (x + w) + "," + y + "H" + (x + r) + "Q" + x + "," + y + " " + x + "," + (y + r) + "V" + (y + h - r) + "Q" + x + "," + (y + h) + " " + (x + r) + "," + (y + h) + "H" + (x + w) + "Z";
    return "M" + x + "," + y + "h" + w + "v" + h + "h" + (-w) + "Z";
  }

  function legend(card, items, kind) {
    var lg = card.querySelector(".legend");
    clear(lg);
    if (!items.length) { lg.hidden = true; return; }
    items.forEach(function (it) {
      var s = el("span");
      var k = it.kind || kind || "";
      if (k !== "note") {
        var sw = el("i", { class: k });
        if (/^line (dash|dot)$/.test(k)) sw.style.borderTopColor = it.color;
        else if (k !== "tick") sw.style.background = it.color;
        if (k === "dot") sw.style.borderColor = it.color;
        s.appendChild(sw);
      } else s.className = "legend-note";
      s.appendChild(el("span", null, it.label));
      lg.appendChild(s);
    });
    lg.hidden = false;
  }

  function seriesLegend(card, w, kind) {
    if (!w.series || w.series.length < 2) { legend(card, []); return; }
    legend(card, w.series.map(function (s) { return { label: s, color: colorOf(w, s) }; }), kind);
  }

  function seriesValues(w, rows) {
    var how = (w.opts && w.opts.agg) || "sum";
    var g = aggregate(rows, ["x", "series"], rateMeasures(w), how);
    if (w.opts && w.opts.rate) g.forEach(function (r) { Object.assign(r, rateFields(r, w.opts, w.format)); });
    return g;
  }
  // the interval whisker: a hairline from low to high with end caps, across the bar's middle
  function whisker(g, horizontal, a, b, at, cap) {
    var gg = g.append("g").attr("class", "whisker");
    if (horizontal) {
      gg.append("line").attr("x1", a).attr("x2", b).attr("y1", at).attr("y2", at);
      [a, b].forEach(function (v) { gg.append("line").attr("x1", v).attr("x2", v).attr("y1", at - cap).attr("y2", at + cap); });
    } else {
      gg.append("line").attr("y1", a).attr("y2", b).attr("x1", at).attr("x2", at);
      [a, b].forEach(function (v) { gg.append("line").attr("y1", v).attr("y2", v).attr("x1", at - cap).attr("x2", at + cap); });
    }
    return gg;
  }

  function xDomain(w, g) {
    var present = new Set(g.map(function (r) { return r.x; }));
    return (w.opts.xOrder || []).filter(function (x) { return present.has(x); });
  }

  function margins(w, left) {
    return { top: w.opts.y_label ? 36 : 24, right: 16, bottom: w.opts.x_label ? 44 : 28, left: left || 56 };
  }

  function leftFor(values, pattern) {
    var maxAbs = d3.max(values, function (v) { return Math.abs(v); }) || 0;
    var tf = axisFormat(pattern, maxAbs);
    var widest = d3.max(values.concat([0]), function (v) { return textWidth(fmt(v, tf)); }) || 20;
    return Math.max(40, Math.min(90, widest + 16));
  }

  // ---------- chart renderers ----------
  function drawLine(w, card, plot, rows) {
    var o = w.opts, g = seriesValues(w, rows);
    var isTime = o.xType === "time";
    var parse = d3.utcParse("%Y-%m-%d");
    var names = w.series && w.series.length ? w.series.filter(function (s) { return g.some(function (r) { return r.series === s; }); }) : [""];
    var stacked = w.type === "area" && names.length > 1;
    var xs = isTime ? Array.from(new Set(g.map(function (r) { return r.x; }))).sort() : xDomain(w, g);
    var byKey = new Map(g.map(function (r) { return [r.x + "\u0000" + r.series, r.y]; }));
    var direct = names.length > 1 && names.length <= 4;
    var vals = g.map(function (r) { return r.y; }).filter(function (v) { return v !== null; });
    var stackData = null;
    if (stacked) {
      var table = xs.map(function (x) { var o2 = { x: x }; names.forEach(function (s) { o2[s] = byKey.get(x + "\u0000" + s) || 0; }); return o2; });
      stackData = d3.stack().keys(names).offset(d3.stackOffsetDiverging)(table);
      vals = vals.concat(stackData.flat().map(function (d) { return d[1]; }), stackData.flat().map(function (d) { return d[0]; }));
    }
    var ctl = null;
    if (o.control && names.length === 1) {
      var cpts = xs.map(function (xv) { return { x: xv, y: byKey.get(xv + "\u0000" + names[0]) }; })
        .filter(function (p) { return p.y !== null && p.y !== undefined; });
      ctl = xmr(cpts.map(function (p) { return p.y; }));
      ctl.pts = cpts;
      if (ctl.mean !== null) vals = vals.concat([ctl.lo, ctl.hi]);
    }
    var hi = d3.max(vals) || 1, dmin = d3.min(vals) || 0;
    // bars and areas start at zero; a line whose values sit in a narrow band (all above zero, spread under
    // half the top value) zooms to that band so the movement the title talks about is visible
    var lo = (w.type === "line" && dmin > 0 && hi - dmin < 0.5 * hi) ? dmin - (hi - dmin) * 0.25 : Math.min(0, dmin);
    var m = margins(w, leftFor([lo, hi], w.format));
    if (direct) m.right = Math.min(120, 12 + d3.max(names, function (s) { return textWidth(s); }));
    var f = frame(w, plot, m);
    var y = d3.scaleLinear().domain([lo, hi === lo ? lo + 1 : hi]).nice().range([f.h, 0]);
    var x = isTime ? d3.scaleUtc().domain(d3.extent(xs, function (d) { return parse(d); })).range([0, f.w])
      : d3.scalePoint().domain(xs).range([0, f.w]).padding(0.3);
    var X = function (d) { return isTime ? x(parse(d)) : x(d); };
    yAxis(f, y, w, w.format);
    if (isTime) {
      var maxTicks = Math.max(2, Math.floor(f.w / 70));
      var axis = d3.axisBottom(x).tickSize(0).tickPadding(8);
      if (monthLabeller(xs)) {
        var stepM = Math.max(1, Math.ceil(xs.length / maxTicks));
        var tv = xs.filter(function (d, i) { return i % stepM === 0; });
        axis.tickValues(tv.map(parse)).tickFormat(function (d, i) { return monthLabeller(tv)(tv[i], i); });
      } else axis.ticks(Math.max(2, Math.floor(f.w / 90)));
      var ax = f.g.append("g").attr("class", "axis").attr("transform", "translate(0," + f.h + ")").call(axis);
      ax.select(".domain").attr("stroke", "var(--axis)");
    } else categoryAxis(f, x, xs);
    xAxisTitle(f, o.x_label); yAxisTitle(f, o.y_label);
    if (lo < 0) f.g.append("line").attr("x1", 0).attr("x2", f.w).attr("y1", y(0)).attr("y2", y(0)).attr("stroke", "var(--axis)");
    if (ctl && ctl.mean !== null) {
      // normal variation: a faint band from the lower to the upper limit, the mean as a dashed line
      f.g.append("rect").attr("class", "ctl-band").attr("x", 0).attr("width", f.w)
        .attr("y", y(ctl.hi)).attr("height", Math.max(0, y(ctl.lo) - y(ctl.hi)));
      f.g.append("line").attr("class", "ctl-mean").attr("x1", 0).attr("x2", f.w).attr("y1", y(ctl.mean)).attr("y2", y(ctl.mean));
    }
    var ends = [];
    names.forEach(function (s, si) {
      var color = names.length > 1 || w.series.length ? colorOf(w, s) : "var(--s1)";
      var pts = xs.map(function (xv) { return { x: xv, y: byKey.has(xv + "\u0000" + s) ? byKey.get(xv + "\u0000" + s) : null }; });
      if (stacked) {
        var layer = stackData[si];
        f.g.append("path").datum(layer).attr("class", "mark").style("fill", color).style("fill-opacity", 0.22)
          .attr("d", d3.area().x(function (d, i) { return X(xs[i]); }).y0(function (d) { return y(d[0]); }).y1(function (d) { return y(d[1]); }));
        f.g.append("path").datum(layer).attr("fill", "none").style("stroke", color).attr("stroke-width", 2)
          .attr("stroke-linejoin", "round").attr("stroke-linecap", "round")
          .attr("d", d3.line().x(function (d, i) { return X(xs[i]); }).y(function (d) { return y(d[1]); }));
        var lastL = layer[layer.length - 1];
        if (lastL) ends.push({ s: s, y: y(lastL[1]), color: color });
        return;
      }
      var defined = function (d) { return d.y !== null && d.y !== undefined; };
      if (w.type === "area") {
        f.g.append("path").datum(pts).style("fill", color).style("fill-opacity", 0.1)
          .attr("d", d3.area().defined(defined).x(function (d) { return X(d.x); }).y0(y(Math.max(0, lo))).y1(function (d) { return y(d.y); }));
      }
      f.g.append("path").datum(pts).attr("class", "mark").attr("fill", "none").style("stroke", color).attr("stroke-width", 2)
        .attr("stroke-linejoin", "round").attr("stroke-linecap", "round")
        .attr("d", d3.line().defined(defined).x(function (d) { return X(d.x); }).y(function (d) { return y(d.y); }));
      var last = pts.filter(defined).pop();
      if (last) {
        f.g.append("circle").attr("cx", X(last.x)).attr("cy", y(last.y)).attr("r", 4).style("fill", color)
          .style("stroke", "var(--surface)").attr("stroke-width", 2);
        ends.push({ s: s, y: y(last.y), x: X(last.x), color: color, v: last.y });
      }
    });
    if (ctl) {
      if (ctl.mean !== null) {
        var sig = {};
        ctl.outside.concat(ctl.run).forEach(function (k) { sig[k] = true; });
        Object.keys(sig).forEach(function (k) {
          var p = ctl.pts[+k];
          f.g.append("circle").attr("class", "ctl-signal" + (ctl.outside.indexOf(+k) >= 0 ? " out" : ""))
            .attr("cx", X(p.x)).attr("cy", y(p.y)).attr("r", 5);
        });
      }
      var cap = ctl.verdict === "change"
        ? "Change: " + [ctl.outside.length ? ctl.outside.length + " outside the limits" : "", ctl.run.length ? "a run of 8+ on one side" : ""].filter(Boolean).join(", ")
        : ctl.verdict === "too few points" ? "Under 8 points: no limits" : "Within normal variation";
      f.g.append("text").attr("class", "lbl ctl-cap").attr("x", 0).attr("y", -8).text(cap + " (XmR)");
    }
    var labelled = false;
    if (direct) {
      ends.sort(function (a, b) { return a.y - b.y; });
      var clash = ends.some(function (e, i) { return i > 0 && e.y - ends[i - 1].y < 14; });
      labelled = !clash && ends.length === names.length;
      if (!clash) ends.forEach(function (e) {
        f.g.append("text").attr("class", "direct").attr("x", f.w + 8).attr("y", e.y).attr("dy", "0.32em").text(truncate(e.s, m.right - 12));
      });
    }
    if (names.length === 1 && ends.length) {
      // single series: label the latest value
      var e = ends[0];
      if (e.v !== undefined) f.g.append("text").attr("class", "val").attr("x", e.x).attr("y", e.y - 10).attr("text-anchor", "end").text(fmt(e.v, w.format));
    }
    // direct labels at the line ends replace the legend; it comes back only when they would collide
    if (labelled) legend(card, []); else seriesLegend(card, w, "line");
    var step = xs.length > 1 ? Math.abs(X(xs[1]) - X(xs[0])) : f.w;
    var points = xs.map(function (xv) {
      var cx = X(xv);
      var rowsT = names.map(function (s) {
        var v = byKey.get(xv + "\u0000" + s);
        return { color: names.length > 1 || w.series.length ? colorOf(w, s) : "var(--s1)", label: s, value: v === undefined || v === null ? "no value" : fmt(v, w.format) };
      });
      return { cx: cx + m.left, cy: m.top + f.h / 2, x0: cx + m.left - step / 2, x1: cx + m.left + step / 2, y0: 0, y1: f.H, head: String(xv), rows: rowsT };
    });
    interact(w, f.svg, points, { crosshair: [m.top, m.top + f.h] });
  }
  function drawColumns(w, card, plot, rows) {
    var o = w.opts, g = seriesValues(w, rows);
    var xs = xDomain(w, g);
    var names = w.series && w.series.length ? w.series.filter(function (s) { return g.some(function (r) { return r.series === s; }); }) : [""];
    var stacked = w.type === "stacked_column";
    var horizontal = w.type === "grouped_bar" && o.horizontal;
    var byKey = new Map(g.map(function (r) { return [r.x + "\u0000" + r.series, r.y || 0]; }));
    var table = xs.map(function (x) { var r = { x: x }; names.forEach(function (s) { r[s] = byKey.get(x + "\u0000" + s) || 0; }); return r; });
    var lo, hi, stackData;
    if (stacked) {
      stackData = d3.stack().keys(names).offset(d3.stackOffsetDiverging)(table);
      lo = Math.min(0, d3.min(stackData, function (l) { return d3.min(l, function (d) { return d[0]; }); }));
      hi = Math.max(0, d3.max(stackData, function (l) { return d3.max(l, function (d) { return d[1]; }); }));
    } else {
      lo = Math.min(0, d3.min(g, function (r) { return r.y; }) || 0);
      hi = Math.max(0, d3.max(g, function (r) { return r.y; }) || 0);
      if (o.rate) g.forEach(function (r) {
        if (r.lowv !== null && r.lowv !== undefined) lo = Math.min(lo, r.lowv);
        if (r.highv !== null && r.highv !== undefined) hi = Math.max(hi, r.highv);
      });
    }
    if (hi === lo) hi = lo + 1;
    if (horizontal) return drawGroupedHorizontal(w, card, plot, xs, names, byKey, lo, hi);
    var vband = w.type === "grouped_bar" && o.band;
    if (vband) { lo = Math.min(lo, vband[0]); hi = Math.max(hi, vband[1]); }
    var m = margins(w, leftFor([lo, hi], w.format));
    var f = frame(w, plot, m);
    var y = d3.scaleLinear().domain([lo, hi]).nice().range([f.h, 0]);
    if (vband) {
      f.g.append("rect").attr("class", "band-rect").attr("x", 0).attr("width", f.w).attr("y", y(vband[1])).attr("height", y(vband[0]) - y(vband[1]));
      f.g.append("text").attr("class", "lbl").attr("x", f.w).attr("y", y(vband[1]) - 4).attr("text-anchor", "end")
        .text("Band " + fmt(vband[0], w.format) + " to " + fmt(vband[1], w.format));
    }
    var x = d3.scaleBand().domain(xs).range([0, f.w]).paddingInner(0.25).paddingOuter(0.1);
    yAxis(f, y, w, w.format);
    categoryAxis(f, x, xs);
    xAxisTitle(f, o.x_label); yAxisTitle(f, o.y_label);
    var bw = Math.min(24, x.bandwidth());
    var points = [];
    if (stacked) {
      stackData.forEach(function (layer, li) {
        var s = names[li];
        layer.forEach(function (d, i) {
          var y0 = y(d[0]), y1 = y(d[1]);
          var top = Math.min(y0, y1), h = Math.abs(y0 - y1);
          var isTop = li === lastNonZero(stackData, i, d[1] >= d[0]);
          var gap = isTop ? 0 : 2;
          var pos = d[1] >= d[0];
          var path = barPath(x(d.data.x) + (x.bandwidth() - bw) / 2, pos ? top + gap : top, bw, Math.max(0, h - gap), isTop ? 4 : 0, isTop ? (pos ? "top" : "bottom") : "none");
          f.g.append("path").attr("class", "mark").attr("d", path).style("fill", colorOf(w, s)).datum({ x: d.data.x });
        });
      });
      xs.forEach(function (xv) {
        var cx = x(xv) + x.bandwidth() / 2;
        var total = names.reduce(function (a, s) { return a + (byKey.get(xv + "\u0000" + s) || 0); }, 0);
        points.push({
          cx: cx + m.left, cy: m.top + y(Math.max(0, total)), x0: x(xv) + m.left - x.step() * x.paddingInner() / 2, x1: x(xv) + x.bandwidth() + m.left + x.step() * x.paddingInner() / 2, y0: 0, y1: f.H,
          head: String(xv) + " · total " + fmt(total, w.format),
          rows: names.slice().reverse().map(function (s) { return { color: colorOf(w, s), label: s, value: fmt(byKey.get(xv + "\u0000" + s) || 0, w.format) }; }),
          mark: f.g.selectAll(".mark").filter(function (d) { return d && d.x === xv; })
        });
      });
    } else {
      var inner = d3.scaleBand().domain(names).range([0, Math.min(x.bandwidth(), names.length * (bw + 2))]).paddingInner(names.length > 1 ? 0.08 : 0);
      var sub = Math.min(24, inner.bandwidth());
      xs.forEach(function (xv) {
        var gx = x(xv) + (x.bandwidth() - inner.range()[1]) / 2;
        names.forEach(function (s) {
          var v = byKey.get(xv + "\u0000" + s) || 0;
          var y0 = y(0), y1 = y(v);
          var path = barPath(gx + inner(s) + (inner.bandwidth() - sub) / 2, Math.min(y0, y1), sub, Math.abs(y0 - y1), 4, v >= 0 ? "top" : "bottom");
          var chl = o.highlight ? [].concat(o.highlight).map(String) : null;
          var fill = chl && names.length === 1 ? (chl.indexOf(String(xv)) >= 0 ? "var(--s1)" : "var(--other)") : seriesFill(w, s);
          f.g.append("path").attr("class", "mark").attr("d", path).style("fill", fill).datum({ x: xv });
        });
        var colHl = o.highlight ? [].concat(o.highlight).map(String) : null;
        var rr = o.rate ? (g.filter(function (r) { return r.x === xv; })[0] || {}) : null;
        var top1 = null;
        if (rr && rr.lowv !== null && rr.lowv !== undefined && rr.highv !== null && rr.highv !== undefined) {
          whisker(f.g, false, y(rr.lowv), y(rr.highv), x(xv) + x.bandwidth() / 2, Math.min(5, sub / 2));
          top1 = y(rr.highv);
        }
        var v1 = byKey.get(xv + "\u0000" + names[0]) || 0;
        var ly = v1 >= 0 ? Math.min(y(v1), top1 === null ? Infinity : top1) - 6 : y(v1) + 14;
        var showVal = names.length === 1 && x.bandwidth() >= 28 && xs.length <= 16 && (!colHl || colHl.indexOf(String(xv)) >= 0);
        if (showVal) f.g.append("text").attr("class", "val").attr("x", x(xv) + x.bandwidth() / 2).attr("y", ly).attr("text-anchor", "middle").text(fmt(v1, w.format));
        // a small sample is always said, highlighted or not
        if (rr && rr.sample) f.g.append("text").attr("class", "lbl small-n-lbl").attr("x", x(xv) + x.bandwidth() / 2).attr("y", showVal ? ly - 14 : ly).attr("text-anchor", "middle").text("small sample");
        if (rr && rr.sample) f.g.selectAll(".mark").filter(function (d) { return d && d.x === xv; }).classed("small-n", true);
        points.push({
          cx: x(xv) + x.bandwidth() / 2 + m.left, cy: m.top + f.h / 2, x0: x(xv) + m.left - x.step() * x.paddingInner() / 2, x1: x(xv) + x.bandwidth() + m.left + x.step() * x.paddingInner() / 2, y0: 0, y1: f.H,
          head: String(xv),
          rows: names.map(function (s) { return { color: seriesFill(w, s), label: s || o.y_label, value: rr ? rateText(w, rr) : fmt(byKey.get(xv + "\u0000" + s) || 0, w.format) }; }),
          mark: f.g.selectAll(".mark").filter(function (d) { return d && d.x === xv; })
        });
      });
    }
    if (lo < 0) f.g.append("line").attr("x1", 0).attr("x2", f.w).attr("y1", y(0)).attr("y2", y(0)).attr("stroke", "var(--axis)");
    seriesLegend(card, w);
    interact(w, f.svg, points);
  }

  function lastNonZero(stackData, i, positive) {
    var idx = -1;
    stackData.forEach(function (layer, li) {
      var d = layer[i];
      if (d[1] !== d[0] && (d[1] >= d[0]) === positive) idx = li;
    });
    return idx;
  }

  function drawGroupedHorizontal(w, card, plot, xs, names, byKey, lo, hi) {
    var o = w.opts;
    var lc = labelColumn(plot, xs), labelW = lc.w, band = o.band;
    if (band) { lo = Math.min(lo, band[0]); hi = Math.max(hi, band[1]); }
    var rowH = Math.max(lc.wraps ? 32 : 16, names.length * 10 + 10);
    if (!isMobile()) plot.style.minHeight = Math.min(2000, xs.length * rowH + 60) + "px";
    else plot.style.height = Math.min(2000, xs.length * rowH + 60) + "px";
    var m = { top: band ? 34 : 24, right: 56, bottom: 32, left: labelW };
    var f = frame(w, plot, m);
    var x = d3.scaleLinear().domain([lo, hi]).nice().range([0, f.w]);
    var y = d3.scaleBand().domain(xs).range([0, f.h]).paddingInner(0.3);
    if (band) bandRect(f, x, band, w.format);
    var inner = d3.scaleBand().domain(names).range([0, y.bandwidth()]).paddingInner(0.15);
    var bh = Math.min(10, inner.bandwidth());
    var tv = tickVals(x, Math.max(2, Math.min(5, Math.floor(f.w / 70))), w.format);
    var tf = axisFormat(w.format, Math.max(Math.abs(lo), Math.abs(hi)), tv);
    f.g.append("g").attr("class", "gridline").attr("transform", "translate(0," + f.h + ")").call(d3.axisBottom(x).tickValues(tv).tickSize(-f.h).tickFormat(""));
    f.g.append("g").attr("class", "axis").attr("transform", "translate(0," + f.h + ")").call(d3.axisBottom(x).tickValues(tv).tickSize(0).tickPadding(8).tickFormat(function (v) { return fmt(v, tf); })).select(".domain").remove();
    if (!band) f.g.append("text").attr("class", "axis-title").attr("x", f.w).attr("y", -10).attr("text-anchor", "end").text(o.y_label || "");
    var points = [];
    xs.forEach(function (xv) {
      catLabel(f.g, xv, -8, y(xv) + y.bandwidth() / 2, "end", labelW - 12);
      names.forEach(function (s) {
        var v = byKey.get(xv + "\u0000" + s) || 0;
        var x0 = x(0), x1 = x(v);
        f.g.append("path").attr("class", "mark").datum({ x: xv }).style("fill", colorOf(w, s))
          .attr("d", barPath(Math.min(x0, x1), y(xv) + inner(s) + (inner.bandwidth() - bh) / 2, Math.abs(x1 - x0), bh, 4, v >= 0 ? "right" : "left"));
      });
      points.push({
        cx: m.left + f.w / 2, cy: m.top + y(xv) + y.bandwidth() / 2, x0: 0, x1: f.W, y0: m.top + y(xv) - 4, y1: m.top + y(xv) + y.bandwidth() + 4,
        head: String(xv), rows: names.map(function (s) { return { color: colorOf(w, s), label: s, value: fmt(byKey.get(xv + "\u0000" + s) || 0, w.format) }; }),
        mark: f.g.selectAll(".mark").filter(function (d) { return d && d.x === xv; })
      });
    });
    if (lo < 0) f.g.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", 0).attr("y2", f.h).attr("stroke", "var(--axis)");
    seriesLegend(card, w);
    interact(w, f.svg, points);
  }

  // the shaded acceptable band behind horizontal bars, captioned above the plot
  function bandRect(f, x, band, pattern) {
    f.g.append("rect").attr("class", "band-rect").attr("x", x(band[0])).attr("width", x(band[1]) - x(band[0])).attr("y", 0).attr("height", f.h);
    f.g.append("text").attr("class", "lbl").attr("x", (x(band[0]) + x(band[1])) / 2).attr("y", -8).attr("text-anchor", "middle")
      .text("Band " + fmt(band[0], pattern) + " to " + fmt(band[1], pattern));
  }

  function drawHbar(w, card, plot, rows) {
    var o = w.opts, g = seriesValues(w, rows);
    var xs = xDomain(w, g);
    var byX = new Map(g.map(function (r) { return [r.x, r.y]; }));
    var byR = new Map(g.map(function (r) { return [r.x, r]; }));
    var vals = xs.map(function (x) { return byX.get(x) || 0; });
    var ends = o.rate ? g.reduce(function (a, r) { return a.concat([r.lowv, r.highv].filter(function (v) { return v !== null && v !== undefined; })); }, []) : [];
    var band = o.band;
    var lo = Math.min(0, d3.min(vals) || 0, band ? band[0] : 0, d3.min(ends) || 0), hi = Math.max(0, d3.max(vals) || 0, band ? band[1] : 0, d3.max(ends) || 0);
    if (o.diverging) { var ext = Math.max(Math.abs(lo), Math.abs(hi)) || 1; lo = -ext; hi = ext; }
    if (hi === lo) hi = lo + 1;
    var lc = labelColumn(plot, xs), labelW = lc.w;
    var rowH = lc.wraps && !o.diverging ? 34 : 26;
    var need = xs.length * rowH + 64;
    if (isMobile()) plot.style.height = need + "px"; else plot.style.minHeight = need + "px";
    var valW = d3.max(vals, function (v) { return textWidth(fmt(v, w.format)); }) || 30;
    if (o.rate && g.some(function (r) { return r.sample; })) valW += textWidth(" · small sample", 11);
    var m = { top: band ? 34 : 24, right: valW + 16, bottom: 32, left: labelW };
    if (o.diverging) m.left = 8;  // category labels sit beside zero, on the side away from the bar
    var f = frame(w, plot, m);
    var x = d3.scaleLinear().domain([lo, hi]).nice().range([0, f.w]);
    var y = d3.scaleBand().domain(xs).range([0, f.h]).paddingInner(0.35).paddingOuter(0.1);
    var bh = Math.min(16, y.bandwidth());
    var tv = tickVals(x, Math.max(2, Math.min(5, Math.floor(f.w / 70))), w.format);
    var tf = axisFormat(w.format, Math.max(Math.abs(lo), Math.abs(hi)), tv);
    if (band) bandRect(f, x, band, w.format);
    f.g.append("g").attr("class", "gridline").attr("transform", "translate(0," + f.h + ")").call(d3.axisBottom(x).tickValues(tv).tickSize(-f.h).tickFormat(""));
    f.g.append("g").attr("class", "axis").attr("transform", "translate(0," + f.h + ")").call(d3.axisBottom(x).tickValues(tv).tickSize(0).tickPadding(8).tickFormat(function (v) { return fmt(v, tf); })).select(".domain").remove();
    if (!band) f.g.append("text").attr("class", "axis-title").attr("x", f.w).attr("y", -10).attr("text-anchor", "end").text(o.y_label || "");
    var hl = o.highlight ? [].concat(o.highlight).map(String) : null;
    var points = [];
    xs.forEach(function (xv) {
      var v = byX.get(xv) || 0;
      var x0 = x(0), x1 = x(v);
      var color = o.diverging ? (v < 0 ? "var(--neg)" : "var(--pos)") : (xv === "Other" ? "var(--other)" : (hl && hl.indexOf(String(xv)) < 0 ? "var(--other)" : "var(--s1)"));
      var yy = y(xv) + (y.bandwidth() - bh) / 2;
      var picked = !hl || hl.indexOf(String(xv)) >= 0;
      var mark = f.g.append("path").attr("class", "mark" + (o.diverging && !picked ? " recede" : "")).style("fill", color)
        .attr("d", barPath(Math.min(x0, x1), yy, Math.abs(x1 - x0), bh, 4, v >= 0 ? "right" : "left"));
      if (o.diverging) {
        f.g.append("text").attr("class", "lbl").attr("x", v < 0 ? x(0) + 8 : x(0) - 8).attr("y", yy + bh / 2).attr("dy", "0.32em")
          .attr("text-anchor", v < 0 ? "start" : "end").text(truncate(xv, f.w / 2 - 12)).append("title").text(xv);
      } else catLabel(f.g, xv, -8, yy + bh / 2, "end", labelW - 12);
      var rr = byR.get(xv) || {}, lx = x1;
      if (o.rate && rr.lowv !== null && rr.lowv !== undefined && rr.highv !== null && rr.highv !== undefined) {
        whisker(f.g, true, x(rr.lowv), x(rr.highv), yy + bh / 2, Math.min(5, bh / 2));
        lx = v >= 0 ? Math.max(x1, x(rr.highv)) : Math.min(x1, x(rr.lowv));
      }
      if (o.rate && rr.sample) mark.classed("small-n", true);
      // with a highlight, only the bars the title talks about carry a value label; the axis covers the rest
      if (picked) f.g.append("text").attr("class", "val").attr("x", v >= 0 ? lx + 6 : lx - 6).attr("y", yy + bh / 2).attr("dy", "0.32em")
        .attr("text-anchor", v >= 0 ? "start" : "end").text(fmt(v, w.format) + (o.rate && rr.sample ? " · small sample" : ""));
      else if (o.rate && rr.sample) f.g.append("text").attr("class", "lbl small-n-lbl").attr("x", v >= 0 ? lx + 6 : lx - 6).attr("y", yy + bh / 2).attr("dy", "0.32em")
        .attr("text-anchor", v >= 0 ? "start" : "end").text("small sample");
      points.push({ cx: m.left + Math.max(x0, x1), cy: m.top + yy + bh / 2, x0: 0, x1: f.W, y0: m.top + y(xv) - 4, y1: m.top + y(xv) + y.bandwidth() + 4,
        head: String(xv), rows: [{ color: color, label: o.y_label, value: o.rate ? rateText(w, rr) : fmt(v, w.format) }], mark: mark });
    });
    f.g.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", 0).attr("y2", f.h).attr("stroke", "var(--axis)");
    var dl = o.diverging_labels || ["Below zero", "Above zero"];
    legend(card, o.diverging ? [{ label: dl[1], color: "var(--pos)" }, { label: dl[0], color: "var(--neg)" }] : []);
    interact(w, f.svg, points);
  }

  function drawScatter(w, card, plot, rows) {
    var o = w.opts;
    var pts = rows.filter(function (r) { return r.x !== null && r.y !== null; });
    var xe = d3.extent(pts, function (r) { return r.x; }), ye = d3.extent(pts, function (r) { return r.y; });
    var m = margins(w, leftFor([ye[0] || 0, ye[1] || 1], w.format));
    m.bottom = 44;
    var f = frame(w, plot, m);
    var x = d3.scaleLinear().domain([Math.min(0, xe[0]), xe[1] === xe[0] ? xe[0] + 1 : xe[1]]).nice().range([0, f.w]);
    var y = d3.scaleLinear().domain([Math.min(0, ye[0]), ye[1] === ye[0] ? ye[0] + 1 : ye[1]]).nice().range([f.h, 0]);
    yAxis(f, y, w, w.format);
    var xtf = axisFormat(o.x_format, Math.max(Math.abs(x.domain()[0]), Math.abs(x.domain()[1])), x.ticks(Math.max(2, Math.floor(f.w / 90))));
    f.g.append("g").attr("class", "axis").attr("transform", "translate(0," + f.h + ")").call(d3.axisBottom(x).ticks(Math.max(2, Math.floor(f.w / 90))).tickSize(0).tickPadding(8).tickFormat(function (v) { return fmt(v, xtf); })).select(".domain").attr("stroke", "var(--axis)");
    xAxisTitle(f, o.x_label); yAxisTitle(f, o.y_label);
    var r = pts.length > 800 ? 2.5 : 4;
    var points = [];
    pts.forEach(function (p) {
      var color = w.series && w.series.length ? colorOf(w, p.series) : "var(--s1)";
      var c = f.g.append("circle").attr("class", "mark").attr("cx", x(p.x)).attr("cy", y(p.y)).attr("r", r).style("fill", color)
        .style("stroke", "var(--surface)").attr("stroke-width", pts.length > 800 ? 1 : 2);
      points.push({ cx: m.left + x(p.x), cy: m.top + y(p.y), x0: -1, x1: -1, y0: -1, y1: -1, head: p.label || (p.series || ""),
        rows: [{ color: color, label: o.x_label, value: fmt(p.x, o.x_format) }, { color: color, label: o.y_label, value: fmt(p.y, w.format) }], mark: c });
    });
    seriesLegend(card, w);
    interact(w, f.svg, points, { nearest: true });
  }

  function drawHistogram(w, card, plot, rows) {
    var o = w.opts, bins = tableRows(w, rows);
    var m = margins(w, leftFor([0, d3.max(bins, function (b) { return b.count; }) || 1], "0,0"));
    m.bottom = 44;
    if ((o.markers || []).length) m.top += 13 * o.markers.length;  // room for the marker labels
    var f = frame(w, plot, m);
    var x = d3.scaleLinear().domain([o.edges[0], o.edges[o.edges.length - 1]]).range([0, f.w]);
    var y = d3.scaleLinear().domain([0, d3.max(bins, function (b) { return b.count; }) || 1]).nice().range([f.h, 0]);
    yAxis(f, y, w, "0,0");
    var xtf = axisFormat(w.format, Math.max(Math.abs(o.edges[0]), Math.abs(o.edges[o.edges.length - 1])), x.ticks(Math.max(2, Math.floor(f.w / 80))));
    f.g.append("g").attr("class", "axis").attr("transform", "translate(0," + f.h + ")").call(d3.axisBottom(x).ticks(Math.max(2, Math.floor(f.w / 80))).tickSize(0).tickPadding(8).tickFormat(function (v) { return fmt(v, xtf); })).select(".domain").attr("stroke", "var(--axis)");
    xAxisTitle(f, o.x_label); yAxisTitle(f, o.y_label);
    var points = [];
    bins.forEach(function (b) {
      var x0 = x(b.x0) + 1, x1 = x(b.x1) - 1;
      var mark = f.g.append("path").attr("class", "mark").style("fill", "var(--s1)").attr("d", barPath(x0, y(b.count), Math.max(0, x1 - x0), f.h - y(b.count), 4, "top"));
      points.push({ cx: m.left + (x0 + x1) / 2, cy: m.top + y(b.count), x0: m.left + x(b.x0), x1: m.left + x(b.x1), y0: 0, y1: f.H,
        head: fmt(b.x0, w.format) + " to " + fmt(b.x1, w.format), rows: [{ color: "var(--s1)", label: "rows", value: fmt(b.count, "0,0") }], mark: mark });
    });
    // vertical markers (cutoffs, targets) labelled at the top; labels step down when they would touch
    var lastEnd = -1e9, row = 0;
    (o.markers || []).slice().sort(function (a, b) { return a.value - b.value; }).forEach(function (mk) {
      var xx = x(mk.value), txt = mk.label + " " + fmt(mk.value, w.format || "0,0[.]0"), wd = textWidth(txt, 11);
      var anchor = xx > f.w - wd / 2 ? "end" : xx < wd / 2 ? "start" : "middle";
      var x0 = anchor === "end" ? xx - wd : anchor === "start" ? xx : xx - wd / 2;
      row = x0 < lastEnd + 6 ? row + 1 : 0;
      lastEnd = x0 + wd;
      f.g.append("line").attr("class", "milestone").attr("x1", xx).attr("x2", xx).attr("y1", -4 - row * 13).attr("y2", f.h);
      f.g.append("text").attr("class", "ms-lbl").attr("x", xx).attr("y", -8 - row * 13).attr("text-anchor", anchor).text(txt);
    });
    interact(w, f.svg, points);
  }

  // Waterfall y-range. When the totals dwarf the moves (ARR $9.3m, moves of $30k-$450k), a zero
  // baseline turns every move into a sliver. Then the axis starts just below the lowest running
  // level, total bars are cut with a break mark, and a note says so. Mixed-sign data keeps zero.
  function waterfallDomain(bars, isTotal) {
    var levels = [];
    bars.forEach(function (b) { if (isTotal(b)) levels.push(b.end); else levels.push(b.start, b.end); });
    var lo = d3.min(levels), hi = d3.max(levels);
    if (!(lo > 0) || hi <= lo || (hi - lo) > 0.35 * hi) {
      return { lo: Math.min(0, lo, d3.min(bars, function (b) { return Math.min(b.start, b.end); })), hi: Math.max(0, hi), cut: false };
    }
    var floor = lo - (hi - lo) * 0.5;
    var step = Math.pow(10, Math.floor(Math.log10(hi - lo)));
    floor = Math.max(0, Math.floor(floor / step) * step);
    return { lo: floor, hi: hi, cut: floor > 0 };
  }

  function breakMark(g, bx, bw, yy) {
    // two short slanted strokes across the cut bar, on the page surface so they read as a gap
    [0, 6].forEach(function (d) {
      g.append("line").attr("class", "axis-break").attr("x1", bx - 3).attr("x2", bx + bw + 3).attr("y1", yy - d + 3).attr("y2", yy - d - 3)
        .attr("stroke", "var(--surface)").attr("stroke-width", 3);
    });
  }

  function cutNote(f, lo, pat) {
    f.g.append("text").attr("class", "axis-title").attr("x", 0).attr("y", f.h + 40).attr("text-anchor", "start")
      .text("Axis starts at " + fmt(lo, pat) + (f.w < 420 ? "; grey bars cut" : "; grey bars are cut so the changes are visible"));
  }

  function drawWaterfall(w, card, plot, rows) {
    var o = w.opts, steps = tableRows(w, rows);
    var totals = o.totals || [];
    var run = 0, bars = steps.map(function (s) {
      var v = s.y || 0, isTotal = totals.indexOf(s.x) >= 0;
      var start = isTotal ? 0 : run, end = isTotal ? v : run + v;
      run = end;
      return { x: s.x, v: v, start: start, end: end, total: isTotal };
    });
    var dom = waterfallDomain(bars, function (b) { return b.total; });
    var lo = dom.lo, hi = dom.hi;
    var minH = 220 + (w.opts.x_label ? 44 : 28) + (w.opts.y_label ? 36 : 24) + (dom.cut ? 18 : 0);  // a plot area of at least 220px
    if (isMobile()) plot.style.height = Math.max(260, minH) + "px"; else plot.style.minHeight = minH + "px";
    var m = margins(w, leftFor([lo, hi], w.format));
    if (dom.cut) m.bottom += 18;
    var f = frame(w, plot, m);
    var y = d3.scaleLinear().domain([lo, hi === lo ? lo + 1 : hi]).range([f.h, 0]);
    if (!dom.cut) y.nice();
    if (dom.cut) bars.forEach(function (b) { if (b.total) b.start = lo; });
    var x = d3.scaleBand().domain(bars.map(function (b) { return b.x; })).range([0, f.w]).paddingInner(0.3).paddingOuter(0.1);
    yAxis(f, y, w, w.format);
    categoryAxis(f, x, bars.map(function (b) { return b.x; }));
    xAxisTitle(f, o.x_label); yAxisTitle(f, o.y_label);
    var bw = Math.min(24, x.bandwidth());
    var points = [];
    // value labels: drop any that would overlap a neighbour; the tooltip and table still carry every value
    var valText = function (b) { return b.total ? fmt(b.v, w.format) : fmt(b.v, signed(w.format)); };
    var keep = keepLabels(bars.map(function (b) {
      var c = x(b.x) + x.bandwidth() / 2, half = textWidth(valText(b)) / 2;
      return [c - half, c + half];
    }), 6, bars.map(function (b) { return (b.total ? 1e18 : 0) + Math.abs(b.v); }));  // totals, then the biggest moves
    bars.forEach(function (b, i) {
      var color = b.total ? "var(--ink-2)" : (b.v < 0 ? "var(--neg)" : "var(--pos)");
      var top = y(Math.max(b.start, b.end)), h = Math.abs(y(b.start) - y(b.end));
      var bx = x(b.x) + (x.bandwidth() - bw) / 2;
      var mark = f.g.append("path").attr("class", "mark").style("fill", color).attr("d", barPath(bx, top, bw, Math.max(1, h), 4, b.v < 0 && !b.total ? "bottom" : "top"));
      if (i < bars.length - 1) {
        var nb = bars[i + 1];
        f.g.append("line").attr("x1", bx + bw).attr("x2", x(nb.x) + (x.bandwidth() - bw) / 2).attr("y1", y(b.end)).attr("y2", y(b.end)).attr("stroke", "var(--axis)");
      }
      if (dom.cut && b.total) breakMark(f.g, bx, bw, f.h - 14);
      if (keep[i]) f.g.append("text").attr("class", "val").attr("x", bx + bw / 2).attr("y", top - 6).attr("text-anchor", "middle").text(valText(b));
      points.push({ cx: m.left + bx + bw / 2, cy: m.top + top, x0: m.left + x(b.x) - 4, x1: m.left + x(b.x) + x.bandwidth() + 4, y0: 0, y1: f.H, head: String(b.x),
        rows: [{ color: color, label: b.total ? "total" : "change", value: b.total ? fmt(b.v, w.format) : fmt(b.v, signed(w.format)) }, { color: "transparent", label: "running total", value: fmt(b.end, w.format) }], mark: mark });
    });
    if (lo < 0) f.g.append("line").attr("x1", 0).attr("x2", f.w).attr("y1", y(0)).attr("y2", y(0)).attr("stroke", "var(--axis)");
    if (dom.cut) cutNote(f, lo, w.format);
    var items = [];
    if (bars.some(function (b) { return !b.total && b.v >= 0; })) items.push({ label: "Increase", color: "var(--pos)" });
    if (bars.some(function (b) { return !b.total && b.v < 0; })) items.push({ label: "Decrease", color: "var(--neg)" });
    if (bars.some(function (b) { return b.total; })) items.push({ label: "Total", color: "var(--ink-2)" });
    legend(card, items.length > 1 ? items : []);
    interact(w, f.svg, points);
  }

  function drawFunnel(w, card, plot, rows) {
    var steps = tableRows(w, rows);
    var n = steps.length;
    var need = n * 40 + 40;
    if (isMobile()) plot.style.height = need + "px"; else plot.style.minHeight = need + "px";
    var labelW = Math.min(plot.clientWidth * 0.3, 16 + (d3.max(steps, function (s) { return textWidth(s.step); }) || 40));  // wraps beyond 30%
    var numW = 150;
    var m = { top: 24, right: numW, bottom: 8, left: labelW };
    var f = frame(w, plot, m);
    var x = d3.scaleLinear().domain([0, d3.max(steps, function (s) { return s.value; }) || 1]).range([0, f.w]);
    var y = d3.scaleBand().domain(steps.map(function (s) { return s.step; })).range([0, f.h]).paddingInner(0.3);
    var bh = Math.min(20, y.bandwidth());
    f.g.append("text").attr("class", "axis-title").attr("x", f.w + numW - 4).attr("y", -10).attr("text-anchor", "end").text("% of first · % of previous");
    var points = [];
    steps.forEach(function (s, i) {
      var k = n <= 1 ? 1 : 1 + Math.round(i * 5 / (n - 1));
      var color = "var(--o" + (7 - k) + ")";
      var yy = y(s.step) + (y.bandwidth() - bh) / 2;
      var mark = f.g.append("path").attr("class", "mark").style("fill", color).attr("d", barPath(0, yy, Math.max(1, x(s.value)), bh, 4, "right"));
      catLabel(f.g, s.step, -8, yy + bh / 2, "end", labelW - 12);
      f.g.append("text").attr("class", "val").attr("x", Math.max(1, x(s.value)) + 6).attr("y", yy + bh / 2).attr("dy", "0.32em").text(fmt(s.value, w.format));
      f.g.append("text").attr("class", "lbl").attr("x", f.w + numW - 4).attr("y", yy + bh / 2).attr("dy", "0.32em").attr("text-anchor", "end")
        .text(fmt(s.pctFirst, "0.0%") + " · " + (i === 0 ? "–" : fmt(s.pctPrev, "0.0%")));
      points.push({ cx: m.left + x(s.value), cy: m.top + yy + bh / 2, x0: 0, x1: f.W, y0: m.top + y(s.step) - 4, y1: m.top + y(s.step) + y.bandwidth() + 4, head: String(s.step),
        rows: [{ color: color, label: "", value: fmt(s.value, w.format) }, { color: "transparent", label: "of the first step", value: fmt(s.pctFirst, "0.0%") },
               { color: "transparent", label: "of the previous step", value: i === 0 ? "–" : fmt(s.pctPrev, "0.0%") }], mark: mark });
    });
    interact(w, f.svg, points);
  }

  function drawCohort(w, card, plot, rows) {
    var o = w.opts, cr = tableRows(w, rows);
    var periods = o.periods;
    var labelW = Math.min(160, 16 + (d3.max(cr, function (r) { return textWidth(r.cohort); }) || 40));
    var need = cr.length * 28 + 60;
    if (isMobile()) plot.style.height = need + "px"; else plot.style.minHeight = need + "px";
    var m = { top: 36, right: 8, bottom: 8, left: labelW };
    var f = frame(w, plot, m);
    var x = d3.scaleBand().domain(periods.map(String)).range([0, f.w]);
    var y = d3.scaleBand().domain(cr.map(function (r) { return r.cohort; })).range([0, f.h]);
    var all = [];
    cr.forEach(function (r) { periods.forEach(function (p) { var v = r["p:" + p]; if (v !== null && v !== undefined) all.push(v); }); });
    // colour spans the observed range (named in the legend), so a 78-100% retention grid still shows its gradient
    var mx = d3.max(all) || 0, mn = d3.min(all) || 0;
    var step = function (v) { return 1 + Math.min(6, Math.floor((v - mn) / ((mx - mn) || 1) * 7)); };
    f.g.append("text").attr("class", "axis-title").attr("x", 0).attr("y", -22).text(o.period_label);
    periods.forEach(function (p) { f.g.append("text").attr("class", "lbl").attr("x", x(String(p)) + x.bandwidth() / 2).attr("y", -6).attr("text-anchor", "middle").text(String(p)); });
    var fmtC = w.format || (o.rate ? "0%" : "0,0");
    var points = [];
    cr.forEach(function (r) {
      f.g.append("text").attr("class", "lbl").attr("x", -8).attr("y", y(r.cohort) + y.bandwidth() / 2).attr("dy", "0.32em").attr("text-anchor", "end").text(truncate(r.cohort, labelW - 12));
      periods.forEach(function (p) {
        var v = r["p:" + p];
        if (v === null || v === undefined) return;
        var k = step(v);
        var cx = x(String(p)), cy = y(r.cohort);
        var mark = f.g.append("rect").attr("class", "mark").attr("x", cx + 1).attr("y", cy + 1).attr("width", Math.max(0, x.bandwidth() - 2)).attr("height", Math.max(0, y.bandwidth() - 2)).attr("rx", 2).style("fill", "var(--q" + k + ")");
        var txt = fmt(v, fmtC);
        if (x.bandwidth() >= textWidth(txt) + 8 && y.bandwidth() >= 16) {
          f.g.append("text").attr("class", "val-in").attr("x", cx + x.bandwidth() / 2).attr("y", cy + y.bandwidth() / 2).attr("dy", "0.32em").attr("text-anchor", "middle").style("fill", "var(--q" + k + "-ink)").text(txt);
        }
        points.push({ cx: m.left + cx + x.bandwidth() / 2, cy: m.top + cy + y.bandwidth() / 2, x0: m.left + cx, x1: m.left + cx + x.bandwidth(), y0: m.top + cy, y1: m.top + cy + y.bandwidth(),
          head: String(r.cohort) + " · " + o.period_label + " " + p, rows: [{ color: "var(--q" + k + ")", label: "", value: txt }], mark: mark });
      });
    });
    legend(card, [{ label: "Low: " + fmt(mn, fmtC), color: "var(--q1)" }, { label: "High: " + fmt(mx, fmtC), color: "var(--q7)" }]);
    interact(w, f.svg, points);
  }

  function triangle(up) {
    var s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    s.setAttribute("width", "10"); s.setAttribute("height", "10"); s.setAttribute("viewBox", "0 0 10 10"); s.setAttribute("aria-hidden", "true");
    var p = document.createElementNS("http://www.w3.org/2000/svg", "path");
    p.setAttribute("d", up ? "M5 1 L9.5 9 H0.5 Z" : "M5 9 L9.5 1 H0.5 Z");
    p.setAttribute("fill", "currentColor");
    s.appendChild(p);
    return s;
  }

  function drawCounter(w, card, plot, rows) {
    var o = w.opts, r = tableRows(w, rows)[0];
    plot.removeAttribute("tabindex");
    plot.style.minHeight = "0"; plot.style.height = "auto";
    var box = el("div", { class: "counter" });
    plot.appendChild(box);
    if (!r || r.value === null || r.value === undefined) return false;
    box.appendChild(el("p", { class: "big" }, fmt(r.value, w.format)));
    if (r.target !== null && r.target !== undefined) {
      var d = r.value - r.target;
      var good = o.delta_good === "down" ? d <= 0 : d >= 0;
      var flat = Math.abs(d) < 1e-9;
      // a period still running is not a miss yet: neutral text, the share of the period gone, a pace marker
      var running = typeof o.elapsed === "number" && o.elapsed < 1;
      var gone = running ? fmt(o.elapsed * 100, "0%") + " of the " + (o.period_label || "period") + " gone" : "";
      var line = el("p", { class: "delta " + (flat || running ? "flat" : good ? "good" : "bad") });
      if (!flat && !running) line.appendChild(triangle(d > 0));
      var pct = r.target ? " (" + fmt(d / Math.abs(r.target) * 100, "+0.0%") + ")" : "";
      if (running) {
        var share = r.target ? fmt(r.value / Math.abs(r.target) * 100, "0%") + " of " + o.target_label.toLowerCase() : fmt(d, signed(w.format)) + " vs " + o.target_label.toLowerCase();
        line.appendChild(el("span", null, share + " · " + gone));
      } else {
        line.appendChild(el("span", null, fmt(d, signed(w.format)) + pct + " vs " + o.target_label.toLowerCase() + (flat ? "" : good ? ", on the right side" : ", on the wrong side")));
      }
      box.appendChild(line);
      // the signature target tick: value against target on one quiet track
      var width = Math.max(160, Math.min(plot.clientWidth, 420));
      var svg = d3.select(box).append("svg").attr("width", width).attr("height", 28).attr("aria-hidden", "true");
      var mx = Math.max(r.value, r.target) * 1.15 || 1;
      var x = d3.scaleLinear().domain([0, mx]).range([0, width - 2]);
      svg.append("rect").attr("x", 0).attr("y", 10).attr("width", width - 2).attr("height", 8).attr("rx", 4).style("fill", "var(--surface-alt)");
      svg.append("path").style("fill", "var(--s1)").attr("d", barPath(0, 10, Math.max(1, x(Math.max(0, r.value))), 8, 4, "right"));
      svg.append("line").attr("class", "target-tick").attr("x1", x(r.target)).attr("x2", x(r.target)).attr("y1", 4).attr("y2", 24);
      var vs = o.target_label + " " + fmt(r.target, w.format);
      if (running) {
        var pace = r.target * o.elapsed;
        svg.append("line").attr("class", "pace-tick").attr("x1", x(pace)).attr("x2", x(pace)).attr("y1", 4).attr("y2", 24);
        vs += " · Even pace to date " + fmt(pace, w.format) + " (dashed)";
      }
      box.appendChild(el("p", { class: "vs" }, vs));
    }
    return true;
  }

  function drawBulletOrRange(w, card, plot, rows) {
    var o = w.opts, items = tableRows(w, rows), isRange = w.type === "range";
    var labelW = items.some(function (r) { return r.category; }) ? Math.min(plot.clientWidth * 0.3, 16 + (d3.max(items, function (r) { return textWidth(r.category); }) || 0)) : 8;
    var valW = 0;
    // a labelled range is two methods (a point and a separate low-high bar), so the point is not shown as its centre
    var rangeText = function (r) { return fmt(r.point, w.format) + (o.low_label ? " vs " : " (") + fmt(r.low, w.format) + "–" + fmt(r.high, w.format) + (o.low_label ? "" : ")"); };
    items.forEach(function (r) {
      valW = Math.max(valW, isRange ? textWidth(rangeText(r)) : textWidth(fmt(r.value, w.format)) + (r.target !== undefined && r.target !== null ? textWidth(" of " + fmt(r.target, w.format)) : 0));
    });
    // value labels sit right of the track when that leaves the track at least half the width; otherwise under it
    var under = plot.clientWidth - labelW - Math.min(220, valW + 16) < plot.clientWidth * 0.5;
    var need = items.length * (under ? 60 : 44) + 48;
    if (isMobile()) plot.style.height = need + "px"; else plot.style.minHeight = need + "px";
    var m = { top: 24, right: under ? 16 : Math.min(220, valW + 16), bottom: under ? 44 : 28, left: labelW };
    var f = frame(w, plot, m);
    var hi = d3.max(items, function (r) { return Math.max(r.value || 0, r.target || 0, r.band_high || 0, r.high || 0, r.point || 0); }) || 1;
    var lo = Math.min(0, d3.min(items, function (r) { return Math.min(r.value || 0, r.low || 0, r.band_low || 0); }) || 0);
    var x = d3.scaleLinear().domain([lo, hi * 1.05]).nice().range([0, f.w]);
    var y = d3.scaleBand().domain(items.map(function (r, i) { return String(i); })).range([0, under ? f.h - 22 : f.h]).paddingInner(0.35);
    var nt = Math.max(2, Math.min(5, Math.floor(f.w / 60)));
    var tv = tickVals(x, nt, w.format);
    var tf = axisFormat(w.format, Math.max(Math.abs(lo), hi), tv);
    f.g.append("g").attr("class", "gridline").attr("transform", "translate(0," + f.h + ")").call(d3.axisBottom(x).tickValues(tv).tickSize(-f.h).tickFormat(""));
    f.g.append("g").attr("class", "axis").attr("transform", "translate(0," + f.h + ")").call(d3.axisBottom(x).tickValues(tv).tickSize(0).tickPadding(8).tickFormat(function (v) { return fmt(v, tf); })).select(".domain").remove();
    var points = [];
    items.forEach(function (r, i) {
      var cy = y(String(i)) + y.bandwidth() / 2, bh = Math.min(12, y.bandwidth());
      if (r.category) catLabel(f.g, r.category, -8, cy, "end", labelW - 12);
      var mark, rowsT;
      if (isRange) {
        f.g.append("rect").attr("x", x(r.low)).attr("y", cy - 4).attr("width", Math.max(2, x(r.high) - x(r.low))).attr("height", 8).attr("rx", 4).style("fill", "var(--q3)");
        mark = f.g.append("circle").attr("class", "mark").attr("cx", x(r.point)).attr("cy", cy).attr("r", 6).style("fill", "var(--s1)").style("stroke", "var(--surface)").attr("stroke-width", 2);
        rowsT = [{ color: "var(--s1)", label: o.point_label || "Point", value: fmt(r.point, w.format) }, { color: "var(--q3)", label: o.low_label || "Low", value: fmt(r.low, w.format) }, { color: "var(--q3)", label: o.high_label || "High", value: fmt(r.high, w.format) }];
        f.g.append("text").attr("class", "val").attr("x", under ? 0 : f.w + 8).attr("y", under ? cy + bh + 10 : cy).attr("dy", "0.32em").text(rangeText(r));
      } else {
        if (r.band_low !== null && r.band_low !== undefined || r.band_high !== null && r.band_high !== undefined) {
          var b0 = r.band_low === null || r.band_low === undefined ? lo : r.band_low, b1 = r.band_high === null || r.band_high === undefined ? x.domain()[1] : r.band_high;
          f.g.append("rect").attr("class", "band-rect").attr("x", x(b0)).attr("y", cy - bh).attr("width", Math.max(0, x(b1) - x(b0))).attr("height", bh * 2).attr("rx", 2);
        }
        mark = f.g.append("path").attr("class", "mark").style("fill", "var(--s1)").attr("d", barPath(x(Math.min(0, r.value || 0)), cy - bh / 2, Math.abs(x(r.value || 0) - x(0)), bh, 4, (r.value || 0) >= 0 ? "right" : "left"));
        rowsT = [{ color: "var(--s1)", label: "", value: fmt(r.value, w.format) }];
        var label = fmt(r.value, w.format);
        if (r.target !== null && r.target !== undefined) {
          rowsT.push({ color: "var(--ink)", label: o.target_label.toLowerCase(), value: fmt(r.target, w.format) });
          rowsT.push({ color: "transparent", label: "difference", value: fmt(r.value - r.target, signed(w.format)) });
          label += " of " + fmt(r.target, w.format);
        }
        f.g.append("text").attr("class", "val").attr("x", under ? 0 : f.w + 8).attr("y", under ? cy + bh + 10 : cy).attr("dy", "0.32em").text(label);
      }
      if (r.target !== null && r.target !== undefined) {
        f.g.append("line").attr("class", "target-tick").attr("x1", x(r.target)).attr("x2", x(r.target)).attr("y1", cy - bh).attr("y2", cy + bh);
      }
      points.push({ cx: m.left + x(isRange ? r.point : (r.value || 0)), cy: m.top + cy, x0: 0, x1: f.W, y0: m.top + y(String(i)) - 6, y1: m.top + y(String(i)) + y.bandwidth() + 6,
        head: r.category || w.title, rows: rowsT, mark: mark });
    });
    // low, point and high may be different methods (a commit, a model point): the legend names each
    var items2 = isRange ? [{ label: o.point_label || "Point", color: "var(--s1)" }, { label: (o.low_label || "Low") + " to " + (o.high_label || "high"), color: "var(--q3)" }] : [{ label: "Actual", color: "var(--s1)" }];
    if (items.some(function (r) { return r.target !== null && r.target !== undefined; })) items2.push({ label: o.target_label, kind: "tick" });
    legend(card, items2);
    interact(w, f.svg, points);
  }


  // ---------- revenue types (numbers computed in build_dashboard.py / revenue_types.py) ----------

  // horizontal reference lines labelled at the right edge; labels are spread so none overlap
  function refLines(f, y, refs, pattern, right) {
    var items = refs.map(function (r) { return { r: r, y: y(r.value) }; }).sort(function (a, b) { return a.y - b.y; });
    var last = -Infinity;
    items.forEach(function (it) { it.ly = Math.max(it.y, last + 13); last = it.ly; });
    items.forEach(function (it) {
      var target = it.r.label === "Target";
      f.g.append("line").attr("class", target ? "ref-line target" : "ref-line").attr("x1", 0).attr("x2", f.w)
        .attr("y1", it.y).attr("y2", it.y);
      f.g.append("text").attr("class", "lbl ref-lbl").attr("x", f.w + 6).attr("y", it.ly).attr("dy", "0.32em")
        .text(truncate(it.r.label + " " + fmt(it.r.value, pattern), right - 8));
    });
  }

  function drawPacing(w, card, plot, rows) {
    var o = w.opts, pat = w.format || "$0,0";
    var refs = o.refs || [];
    var right = Math.min(150, 16 + (d3.max(refs, function (r) { return textWidth(r.label + " " + fmt(r.value, pat)); }) || 0));
    var vals = [];
    rows.forEach(function (r) { ["actual", "expected", "projected"].forEach(function (k) { if (r[k] !== null && r[k] !== undefined) vals.push(r[k]); }); });
    refs.forEach(function (r) { vals.push(r.value); });
    var hi = d3.max(vals) || 1;
    var m = margins(w, leftFor([0, hi], pat));
    m.right = Math.max(16, right);
    if (isMobile()) plot.style.height = "300px"; else plot.style.minHeight = "280px";
    var f = frame(w, plot, m);
    var x = d3.scaleLinear().domain([1, o.days]).range([0, f.w]);
    var y = d3.scaleLinear().domain([0, hi]).nice().range([f.h, 0]);
    yAxis(f, y, w, pat);
    var ticks = x.ticks(Math.max(2, Math.floor(f.w / 80))).filter(function (v) { return v === Math.round(v); });
    f.g.append("g").attr("class", "axis").attr("transform", "translate(0," + f.h + ")")
      .call(d3.axisBottom(x).tickValues(ticks).tickSize(0).tickPadding(8).tickFormat(function (v) { return "Day " + v; }))
      .select(".domain").attr("stroke", "var(--axis)");
    xAxisTitle(f, o.x_label); yAxisTitle(f, o.y_label);
    refLines(f, y, refs, pat, m.right);
    f.g.append("line").attr("class", "today").attr("x1", x(o.day)).attr("x2", x(o.day)).attr("y1", 0).attr("y2", f.h);
    f.g.append("text").attr("class", "lbl").attr("x", x(o.day)).attr("y", -6).attr("text-anchor", x(o.day) > f.w - 60 ? "end" : "middle")
      .text("Day " + o.day + " of " + o.days);
    var line = function (key) {
      return d3.line().defined(function (r) { return r[key] !== null && r[key] !== undefined; })
        .x(function (r) { return x(r.day); }).y(function (r) { return y(r[key]); });
    };
    if (o.goal !== null && o.goal !== undefined) f.g.append("path").datum(rows).attr("class", "pace-line").attr("d", line("expected"));
    f.g.append("path").datum(rows).attr("class", "proj-line").attr("d", line("projected"));
    f.g.append("path").datum(rows).attr("class", "mark").attr("fill", "none").style("stroke", "var(--s1)").attr("stroke-width", 2.5)
      .attr("stroke-linejoin", "round").attr("d", line("actual"));
    var now = rows.filter(function (r) { return r.day === o.day; })[0];
    if (now) f.g.append("circle").attr("cx", x(o.day)).attr("cy", y(now.actual)).attr("r", 4.5).style("fill", "var(--s1)")
      .style("stroke", "var(--surface)").attr("stroke-width", 2);
    var points = rows.map(function (r) {
      var rs = [];
      if (r.actual !== null && r.actual !== undefined) rs.push({ color: "var(--s1)", label: "Actual to date", value: fmt(r.actual, pat) });
      if (r.expected !== null && r.expected !== undefined) rs.push({ color: "var(--ink-2)", label: "Expected by now (" + o.goal_name + ")", value: fmt(r.expected, pat) });
      if (r.actual !== null && r.actual !== undefined && r.expected) rs.push({ color: "transparent", label: "% of pace", value: fmt(r.actual / r.expected * 100, "0%") });
      if (r.projected !== null && r.projected !== undefined) rs.push({ color: "var(--s1)", label: "Projected", value: fmt(r.projected, pat) });
      var yy = r.actual !== null && r.actual !== undefined ? r.actual : (r.projected || r.expected || 0);
      return { cx: m.left + x(r.day), cy: m.top + y(yy), x0: m.left + x(r.day) - f.w / o.days / 2 - 1, x1: m.left + x(r.day) + f.w / o.days / 2 + 1,
        y0: 0, y1: f.H, head: "Day " + r.day + " of " + o.days + " · " + r.date, rows: rs };
    });
    var items = [{ label: "Actual to date", color: "var(--s1)", kind: "line" }];
    if (o.goal !== null && o.goal !== undefined) items.push({ label: "Expected pace (" + o.goal_name + ")", color: "var(--ink-2)", kind: "line dash" });
    items.push({ label: "Projected", color: "var(--s1)", kind: "line dot" });
    legend(card, items);
    interact(w, f.svg, points, { crosshair: [m.top, m.top + f.h] });
  }

  // one period's bridge as a waterfall: increases and decreases in the diverging pair, totals neutral
  function drawBridge(w, card, plot, rows) {
    var o = w.opts, pat = w.format || "$0,0";
    var sel = localValue(w);
    var steps = rows.filter(function (r) { return String(r.period) === String(sel); });
    var run = 0, bars = steps.map(function (s) {
      var start = s.kind === "total" ? 0 : run, end = s.kind === "total" ? s.value : run + s.value;
      run = end;
      return { x: s.step, v: s.value, start: start, end: end, kind: s.kind };
    });
    if (!bars.length) return false;
    var dom = waterfallDomain(bars, function (b) { return b.kind === "total"; });
    var lo = dom.lo, hi = dom.hi || 1;
    if (isMobile()) plot.style.height = (dom.cut ? 318 : 300) + "px"; else plot.style.minHeight = (dom.cut ? 298 : 280) + "px";
    var m = margins(w, leftFor([lo, hi], pat));
    if (dom.cut) m.bottom += 18;
    var f = frame(w, plot, m);
    var y = d3.scaleLinear().domain([lo, hi]).range([f.h, 0]);
    if (!dom.cut) y.nice();
    if (dom.cut) bars.forEach(function (b) { if (b.kind === "total") b.start = lo; });
    var x = d3.scaleBand().domain(bars.map(function (b) { return b.x; })).range([0, f.w]).paddingInner(0.3).paddingOuter(0.1);
    yAxis(f, y, w, pat);
    categoryAxis(f, x, bars.map(function (b) { return b.x; }));
    var bw = Math.min(40, x.bandwidth());
    var valText = function (b) { return b.kind === "total" ? fmt(b.v, pat) : fmt(b.v, signed(pat)); };
    var keep = keepLabels(bars.map(function (b) { var c = x(b.x) + x.bandwidth() / 2, h2 = textWidth(valText(b)) / 2; return [c - h2, c + h2]; }), 6,
      bars.map(function (b) { return (b.kind === "total" ? 1e18 : 0) + Math.abs(b.v); }));
    var points = [];
    bars.forEach(function (b, i) {
      var color = b.kind === "total" ? "var(--ink-2)" : b.kind === "up" ? "var(--pos)" : "var(--neg)";
      var top = y(Math.max(b.start, b.end)), h = Math.abs(y(b.start) - y(b.end));
      var bx = x(b.x) + (x.bandwidth() - bw) / 2;
      var mark = f.g.append("path").attr("class", "mark").style("fill", color).attr("d", barPath(bx, top, bw, Math.max(1, h), 4, b.kind === "down" ? "bottom" : "top"));
      if (i < bars.length - 1) f.g.append("line").attr("x1", bx + bw).attr("x2", x(bars[i + 1].x) + (x.bandwidth() - bw) / 2).attr("y1", y(b.end)).attr("y2", y(b.end)).attr("stroke", "var(--axis)");
      if (dom.cut && b.kind === "total") breakMark(f.g, bx, bw, f.h - 14);
      if (keep[i]) f.g.append("text").attr("class", "val").attr("x", bx + bw / 2).attr("y", top - 6).attr("text-anchor", "middle").text(valText(b));
      points.push({ cx: m.left + bx + bw / 2, cy: m.top + top, x0: m.left + x(b.x) - 4, x1: m.left + x(b.x) + x.bandwidth() + 4, y0: 0, y1: f.H,
        head: sel + " · " + b.x, rows: [{ color: color, label: b.kind === "total" ? "ARR" : "change", value: valText(b) },
          { color: "transparent", label: "running total", value: fmt(b.end, pat) }], mark: mark });
    });
    if (dom.cut) cutNote(f, lo, pat);
    legend(card, [{ label: "Increase", color: "var(--pos)" }, { label: "Decrease", color: "var(--neg)" }, { label: "Starting and ending ARR", color: "var(--ink-2)" }]);
    interact(w, f.svg, points);
  }

  function drawJourney(w, card, plot, rows) {
    var o = w.opts, acct = localValue(w);
    if (w._jAcct !== acct) { w._jAcct = acct; w._jt = null; }  // a new account starts zoomed out
    var pts = rows.filter(function (r) { return String(r.account) === String(acct); });
    var ms = (o.milestones[acct] || []);
    var chans = o.channels.filter(function (c) { return pts.some(function (r) { return r.channel === c; }); });
    if (!chans.length) return false;
    var parse = function (t) { return new Date(String(t).length > 10 ? String(t) + "Z" : String(t) + "T00:00:00Z"); };
    var DAY = 86400000;
    var dates = pts.map(function (r) { return parse(r.t); }).concat(ms.map(function (mm) { return parse(mm.date); }));
    var ext = d3.extent(dates);
    var pad = Math.max(DAY * 3, (ext[1] - ext[0]) * 0.03);
    var labelW = Math.min(plot.clientWidth * 0.3, 16 + d3.max(chans, function (c) { return textWidth(c); }));
    var laneH = 30;
    var narrow = plot.clientWidth < 600, maxRow = narrow ? 4 : 3;  // milestone label rows above the plot
    var need = chans.length * laneH + 74 + (maxRow + 1) * 13;
    if (isMobile()) plot.style.height = need + "px"; else plot.style.minHeight = need + "px";
    var m = { top: 34 + (maxRow + 1) * 13, right: 16, bottom: 32, left: labelW };
    var f = frame(w, plot, m);
    var x0 = d3.scaleUtc().domain([new Date(+ext[0] - pad), new Date(+ext[1] + pad)]).range([0, f.w]);
    var y = d3.scaleBand().domain(chans).range([0, f.h]).paddingInner(0.2);
    var when = {};
    ms.forEach(function (mm) { if (!when[mm.kind]) when[mm.kind] = parse(mm.date); });
    var close = when.closed_won || when.closed_lost;
    var end = x0.domain()[1];
    var stages = [[when.mql ? "Pre-MQL" : "Before the deal", when.first_touch, when.mql || when.deal_created], ["MQL to deal", when.mql, when.deal_created],
      ["Open deal", when.deal_created, close || (when.deal_created ? end : null)], ["Customer", when.closed_won, when.closed_won ? end : null]];
    var fmtDay = d3.utcFormat("%-d %b %Y");
    var phaseOf = function (d) {
      if (when.closed_won && d >= when.closed_won) return "customer";
      if (when.deal_created && d >= when.deal_created && (!close || d < close)) return "open deal";
      if (close && d >= close) return "after the deal closed";
      if (when.mql && d >= when.mql) return "MQL to deal";
      if (when.first_touch && d >= when.first_touch) return when.mql ? "pre-MQL" : "before the deal";
      return "before the first touch";
    };
    var sinceLast = function (d) {  // the latest milestone on or before d, and how long since
      var prev = null;
      ms.forEach(function (mm) { var md = parse(mm.date); if (md <= d && (!prev || md >= prev.d)) prev = { d: md, label: mm.label }; });
      if (!prev) return "";
      var n = Math.round((d - prev.d) / DAY);
      return n === 0 ? "on the day of " + prev.label.toLowerCase() : n + " day" + (n === 1 ? "" : "s") + " after " + prev.label.toLowerCase();
    };
    // fixed layers: lanes and their labels; moving layers are clipped to the plot area
    chans.forEach(function (c) {
      f.g.append("line").attr("class", "lane").attr("x1", 0).attr("x2", f.w).attr("y1", y(c) + y.bandwidth() / 2).attr("y2", y(c) + y.bandwidth() / 2);
      catLabel(f.g, c, -8, y(c) + y.bandwidth() / 2, "end", labelW - 12);
    });
    var cid = "jclip-" + String(w.id).replace(/[^A-Za-z0-9_-]/g, "");
    f.svg.append("defs").append("clipPath").attr("id", cid).append("rect").attr("x", 0).attr("y", -m.top).attr("width", f.w).attr("height", f.h + m.top);
    var axisG = f.g.append("g").attr("class", "axis").attr("transform", "translate(0," + f.h + ")");
    var moving = f.g.append("g").attr("clip-path", "url(#" + cid + ")");
    var bandG = moving.append("g"), msG = moving.append("g"), dotG = moving.append("g");
    moving.lower(); bandG.lower();
    f.g.selectAll(".lane").lower();
    var points = [], unlabelled = [];
    function render(x) {
      bandG.selectAll("*").remove(); msG.selectAll("*").remove(); dotG.selectAll("*").remove();
      points.length = 0; unlabelled.length = 0;
      stages.forEach(function (st, i) {
        if (!st[1] || !st[2]) return;
        var a = x(st[1]), b = x(st[2]);
        if (b - a < 1) return;
        bandG.append("rect").attr("class", "stage-band s" + (i % 2)).attr("x", a).attr("width", b - a).attr("y", -18).attr("height", f.h + 18);
        var lx = Math.max(a, 0) + 6;
        if (Math.min(b, f.w) - lx > textWidth(st[0], 11) + 6) bandG.append("text").attr("class", "stage-lbl").attr("x", lx).attr("y", -6).attr("text-anchor", "start").text(st[0]);
      });
      var span = (x.domain()[1] - x.domain()[0]) / DAY;
      var ticks = x.ticks(Math.max(2, Math.floor(f.w / 90)));
      axisG.call(d3.axisBottom(x).tickValues(ticks).tickSize(0).tickPadding(8)
        .tickFormat(d3.utcFormat(span < 75 ? "%-d %b" : span < 400 ? "%b %Y" : "%b %Y"))).select(".domain").attr("stroke", "var(--axis)");
      // milestone lines, labelled at the top; labels step down a row when they would touch
      var placed = [];
      ms.forEach(function (mm, i) {
        var md = parse(mm.date), xx = x(md);
        if (xx < -1 || xx > f.w + 1) return;
        var lost = mm.kind === "closed_lost";
        var wdt = textWidth(mm.label, 11) + 8, row = 0;
        var anchor = xx < wdt / 2 ? "start" : xx > f.w - wdt / 2 ? "end" : "middle";
        var a = anchor === "start" ? xx : anchor === "end" ? xx - wdt : xx - wdt / 2;
        var hits = function (r) { return placed.some(function (p) { return p.row === r && a < p.x1 && a + wdt > p.x0; }); };
        while (hits(row) && row < maxRow) row++;
        var hidden = hits(row);  // no free row left: keep the line, name it in the legend note instead
        placed.push({ x0: a, x1: a + wdt, row: row });
        var ly = -(m.top - 16) + row * 13;
        var line = msG.append("line").attr("class", "milestone mark" + (lost ? " lost" : "") + (mm.kind === "renewal" ? " renewal" : "") + (mm.kind === "expansion" ? " expansion" : ""))
          .attr("x1", xx).attr("x2", xx).attr("y1", ly + 4).attr("y2", f.h);
        var prev = i > 0 ? ms[i - 1] : null;
        var hover = milestoneSince(ms, i);
        var nTouch = pts.filter(function (r) { var d = parse(r.t); return d <= md && (!prev || d > parse(prev.date)); }).length;
        var mrows = [{ color: "transparent", label: "since", value: hover.since }];
        if (hover.deal) mrows.push({ color: "transparent", label: "deal", value: hover.deal });
        if (hover.dealGap) mrows.push({ color: "transparent", label: "this deal", value: hover.dealGap });
        mrows.push({ color: "transparent", label: "touchpoints", value: nTouch + (prev ? " since " + prev.label.toLowerCase() : " up to here") });
        points.push({ cx: m.left + xx, cy: m.top + ly, x0: m.left + xx - 4, x1: m.left + xx + 4, y0: m.top + ly - 10, y1: m.top + f.h,
          head: mm.label + " · " + fmtDay(md), rows: mrows, mark: line });
        if (hidden) { unlabelled.push(mm.label + " " + mm.date); return; }
        msG.append("text").attr("class", "ms-lbl" + (lost ? " lost" : "")).attr("x", xx).attr("y", ly).attr("text-anchor", anchor).text(mm.label);
      });
      pts.forEach(function (r) {
        var d = parse(r.t), cx = x(d);
        if (cx < -6 || cx > f.w + 6) return;
        var cy = y(r.channel) + y.bandwidth() / 2;
        var color = seriesFill(w, r.channel);
        var inbound = r.direction === "inbound";
        var dot = !r.direction
          // no direction (a deal update, product usage): a filled square, so it never reads as an outbound touch
          ? dotG.append("rect").attr("class", "mark touch event").attr("x", cx - 4.5).attr("y", cy - 4.5).attr("width", 9).attr("height", 9).style("fill", color)
          : dotG.append("circle").attr("class", "mark touch" + (inbound ? "" : " out")).attr("cx", cx).attr("cy", cy).attr("r", 5)
            .style("fill", inbound ? color : "var(--surface)").style("stroke", color).attr("stroke-width", 2);
        var info = [{ color: color, label: "direction", value: r.direction || "none (an event)" }];
        if (r.subject) info.push({ color: "transparent", label: "what", value: r.subject });
        if (r.person) info.push({ color: "transparent", label: "who", value: r.person });
        if (r.deal) info.push({ color: "transparent", label: "deal", value: r.deal });
        info.push({ color: "transparent", label: "stage", value: phaseOf(d) });
        var since = sinceLast(d);
        if (since) info.push({ color: "transparent", label: "timing", value: since });
        points.push({ cx: m.left + cx, cy: m.top + cy, x0: -1, x1: -1, y0: -1, y1: -1,
          head: String(r.t).replace("T", " ") + " · " + r.channel, rows: info, mark: dot });
      });
    }
    // zoom: buttons, ctrl/⌘ + wheel or pinch, drag to pan when zoomed in, double-click to zoom in
    var zoom = d3.zoom().scaleExtent([1, 80]).extent([[m.left, 0], [m.left + f.w, f.H]]).translateExtent([[m.left, 0], [m.left + f.w, f.H]])
      .filter(function (ev) {
        if (ev.type === "wheel") return ev.ctrlKey || ev.metaKey;
        // touch: a pinch always zooms; one finger pans only once zoomed in, so the page still scrolls
        if (ev.type.indexOf("touch") === 0) return ev.touches.length > 1 || (w._jt && w._jt.k > 1.0001);
        if (ev.type === "dblclick") return true;
        return !ev.button && !!(w._jt && w._jt.k > 1.0001);   // drag pans only when there is somewhere to go
      })
      .on("zoom", function (ev) {
        w._jt = ev.transform;
        render(ev.transform.rescaleX(x0.copy().range([m.left, m.left + f.w])).range([0, f.w]));
        if (reset) reset.disabled = ev.transform.k <= 1.0001;
        f.svg.style("cursor", ev.transform.k > 1.0001 ? "grab" : null);
      });
    var ctl = document.createElement("div");
    ctl.className = "zoom-ctl";
    var mk = function (txt, label) { var b = document.createElement("button"); b.type = "button"; b.textContent = txt; b.setAttribute("aria-label", label); b.title = label; ctl.appendChild(b); return b; };
    var zin = mk("+", "Zoom in on the timeline"), zout = mk("−", "Zoom out"), reset = mk("Reset", "Show the whole timeline");
    zin.onclick = function () { f.svg.transition().duration(200).call(zoom.scaleBy, 2); };
    zout.onclick = function () { f.svg.transition().duration(200).call(zoom.scaleBy, 0.5); };
    reset.onclick = function () { f.svg.transition().duration(200).call(zoom.transform, d3.zoomIdentity); };
    plot.style.position = "relative";
    plot.appendChild(ctl);
    render(x0);
    f.svg.call(zoom).style("touch-action", "pan-y");
    if (w._jt) f.svg.call(zoom.transform, w._jt); else reset.disabled = true;
    var items = chans.map(function (c) { return { label: c, color: seriesFill(w, c) }; });
    var hasDir = pts.some(function (r) { return r.direction; }), hasEvent = pts.some(function (r) { return !r.direction; });
    items.push({ label: (hasDir ? "Filled: inbound · hollow: outbound" : "") + (hasDir && hasEvent ? " · " : "") + (hasEvent ? "square: no direction (deal update, usage)" : ""), kind: "note" });
    items.push({ label: "Zoom with + and −, ctrl or ⌘ + scroll, or a pinch; drag to move along the timeline", kind: "note" });
    if (unlabelled.length) items.push({ label: "Unlabelled lines: " + unlabelled.join(", "), kind: "note" });
    legend(card, items, "dot");
    interact(w, f.svg, points, { nearest: true });
  }

  function drawKpi(w, card) {
    var o = w.opts, box = card.querySelector(".kpi-spark");
    if (!box) return;
    clear(box);
    var width = Math.max(120, Math.min(box.clientWidth || 160, 320)), height = 28;
    var svg = d3.select(box).append("svg").attr("width", width).attr("height", height).attr("aria-hidden", "true");
    if (o.spark && o.spark.length > 1) {
      var x = d3.scaleLinear().domain([0, o.spark.length - 1]).range([2, width - 6]);
      var ys = o.spark.concat(o.target !== null && o.target !== undefined ? [o.target] : []);
      var y = d3.scaleLinear().domain(d3.extent(ys)).nice().range([height - 3, 3]);
      if (o.target !== null && o.target !== undefined) svg.append("line").attr("class", "ref-line target").attr("x1", 0).attr("x2", width).attr("y1", y(o.target)).attr("y2", y(o.target));
      svg.append("path").datum(o.spark).attr("fill", "none").style("stroke", "var(--s1)").attr("stroke-width", 2)
        .attr("d", d3.line().x(function (d, i) { return x(i); }).y(function (d) { return y(d); }));
      svg.append("circle").attr("cx", x(o.spark.length - 1)).attr("cy", y(o.spark[o.spark.length - 1])).attr("r", 3).style("fill", "var(--s1)");
    } else if (o.value_labels || o.value === null || o.value === undefined || o.target === 0) {
      box.hidden = true; return;
    } else if ((o.target === null || o.target === undefined) && /%\s*$/.test(w.format || "")) {
      // a rate with no target: its place on a 0-100% track
      var xp = d3.scaleLinear().domain([0, Math.max(100, o.value)]).range([0, width - 2]);
      svg.append("rect").attr("x", 0).attr("y", 10).attr("width", width - 2).attr("height", 8).attr("rx", 4).style("fill", "var(--surface-alt)");
      svg.append("path").style("fill", "var(--s1)").attr("d", barPath(0, 10, Math.max(1, xp(Math.max(0, o.value))), 8, 4, "right"));
    } else if (o.target_range) {
      var r = o.target_range, mr = Math.max(o.value, r[1]) * 1.15 || 1;
      var xr = d3.scaleLinear().domain([0, mr]).range([0, width - 2]);
      svg.append("rect").attr("x", 0).attr("y", 10).attr("width", width - 2).attr("height", 8).attr("rx", 4).style("fill", "var(--surface-alt)");
      svg.append("rect").attr("class", "band-rect kpi-range").attr("x", xr(r[0])).attr("y", 6).attr("width", Math.max(1, xr(r[1]) - xr(r[0]))).attr("height", 16);
      svg.append("line").attr("class", "target-tick").attr("x1", xr(o.value)).attr("x2", xr(o.value)).attr("y1", 4).attr("y2", 24).style("stroke", "var(--s1)").style("stroke-width", 3);
    } else if (o.target !== null && o.target !== undefined && o.value !== null) {
      var mx = Math.max(o.value, o.target) * 1.15 || 1;
      var xb = d3.scaleLinear().domain([0, mx]).range([0, width - 2]);
      svg.append("rect").attr("x", 0).attr("y", 10).attr("width", width - 2).attr("height", 8).attr("rx", 4).style("fill", "var(--surface-alt)");
      svg.append("path").style("fill", "var(--s1)").attr("d", barPath(0, 10, Math.max(1, xb(Math.max(0, o.value))), 8, 4, "right"));
      svg.append("line").attr("class", "target-tick").attr("x1", xb(o.target)).attr("x2", xb(o.target)).attr("y1", 4).attr("y2", 24);
      if (o.elapsed && o.elapsed < 1) svg.append("line").attr("class", "pace-tick").attr("x1", xb(o.target * o.elapsed)).attr("x2", xb(o.target * o.elapsed)).attr("y1", 4).attr("y2", 24);
    } else { box.hidden = true; return; }
    box.hidden = false;
  }

  // the in-card selector (ARR bridge period, journey account)
  function localValue(w) {
    var card = document.getElementById(w.id), sel = card && card.querySelector(".local select");
    return sel && sel.value ? sel.value : w.opts.selected;
  }
  function localSummary(w) {
    var o = w.opts, v = localValue(w);
    if (o.local === "account") {
      var a = (o.accounts || []).filter(function (x) { return x.id === v; })[0];
      return (a ? a.name : v) + ": " + (o.summaries[v] || "");
    }
    if (o.local === "period" && o.metrics[v]) {
      return periodSummary(o.metrics[v], v, w.format);
    }
    return "";
  }

  function localTitle(w, v) {
    var o = w.opts;
    if (o.local === "account") return (o.titles || {})[v] || "";
    var mt = o.local === "period" && o.metrics[v];
    if (!mt) return "";
    var pat = w.format || "$0,0";
    return "ARR " + (mt.end >= mt.start ? "grew" : "fell") + " from " + fmt(mt.start, pat) + " to " + fmt(mt.end, pat) + " in " + v;
  }

  // ---------- table view ----------
  function renderTable(w, card, rows) {
    var wrap = card.querySelector(".tablewrap");
    var data = tableRows(w, rows);
    var cols = w.table;
    var sortState = wrap._sort || null;
    if (sortState) {
      var c = cols[sortState.i];
      data = data.slice().sort(function (a, b) {
        var va = cellValue(c, a), vb = cellValue(c, b);
        if (va === vb) return 0;
        if (va === null || va === undefined || va === "") return 1;
        if (vb === null || vb === undefined || vb === "") return -1;
        var r = (typeof va === "number" && typeof vb === "number") ? va - vb : String(va).localeCompare(String(vb));
        return sortState.dir === "asc" ? r : -r;
      });
    }
    clear(wrap);
    var table = el("table", { class: "data" });
    table.appendChild(el("caption", { class: "sr" }, w.title));
    var thead = el("thead"), tr = el("tr");
    cols.forEach(function (c, i) {
      var th = el("th", { scope: "col", class: c.num ? "num" : null, "aria-sort": sortState && sortState.i === i ? (sortState.dir === "asc" ? "ascending" : "descending") : null });
      var b = el("button", { type: "button" }, c.label);
      b.addEventListener("click", function () {
        wrap._sort = { i: i, dir: sortState && sortState.i === i && sortState.dir === "desc" ? "asc" : "desc" };
        renderTable(w, card, rows);
        var again = wrap.querySelectorAll("thead button")[i];
        if (again) again.focus();
      });
      th.appendChild(b);
      tr.appendChild(th);
    });
    thead.appendChild(tr);
    table.appendChild(thead);
    var tbody = el("tbody");
    var cap = 500;
    data.slice(0, cap).forEach(function (r) {
      var row = el("tr");
      cols.forEach(function (c, i) {
        var cell = el(i === 0 && !c.num ? "th" : "td", { class: c.num ? "num" : c.wide ? "wide" : null, scope: i === 0 && !c.num ? "row" : null }, cellText(c, r));
        row.appendChild(cell);
      });
      tbody.appendChild(row);
    });
    table.appendChild(tbody);
    wrap.appendChild(table);
    if (data.length > cap) wrap.appendChild(el("p", { class: "note" }, "First " + cap + " of " + data.length.toLocaleString("en-US") + " rows."));
    if (!wrap._hinted) {
      wrap._hinted = true;
      wrap.addEventListener("scroll", function () { scrollHint(wrap); }, { passive: true });
    }
    if (root.requestAnimationFrame) root.requestAnimationFrame(function () { scrollHint(wrap); }); else scrollHint(wrap);
  }

  // a table wider than its card fades at the right edge and says so, until it is scrolled to the end
  function scrollHint(wrap) {
    var card = wrap.closest(".w");
    var hint = card.querySelector(".scroll-hint");
    var more = !wrap.hidden && wrap.scrollWidth - wrap.clientWidth > 2 && wrap.scrollLeft + wrap.clientWidth < wrap.scrollWidth - 2;
    var wide = !wrap.hidden && wrap.scrollWidth - wrap.clientWidth > 2;
    wrap.classList.toggle("more-right", more);
    if (!wide) { if (hint) hint.hidden = true; return; }
    if (!hint) {
      hint = el("p", { class: "scroll-hint", "aria-hidden": "true" }, "Scroll sideways for more columns →");
      wrap.parentNode.insertBefore(hint, wrap);
    }
    hint.hidden = false;
    hint.classList.toggle("done", !more);
  }

  // ---------- per-widget render with states ----------
  var DRAW = {
    line: drawLine, area: drawLine, column: drawColumns, stacked_column: drawColumns, grouped_bar: drawColumns,
    hbar: drawHbar, scatter: drawScatter, histogram: drawHistogram, waterfall: drawWaterfall, funnel: drawFunnel,
    cohort: drawCohort, counter: drawCounter, bullet: drawBulletOrRange, range: drawBulletOrRange,
    pacing: drawPacing, arr_bridge: drawBridge, journey: drawJourney
  };

  function activeFilters() {
    return payload.filters.filter(function (f) {
      var v = state[f.key];
      return v && (typeof v === "string" ? v !== "" : (v.from || v.to));
    });
  }

  function setState(card, kind, message, withClear) {
    var box = card.querySelector(".state");
    card.setAttribute("data-state", kind);
    if (!box) return;
    clear(box);
    if (!message) { box.hidden = true; return; }
    box.appendChild(el("span", null, message));
    if (withClear) {
      var b = el("button", { type: "button", class: "tbl-toggle" }, "Clear filters");
      b.addEventListener("click", clearFilters);
      box.appendChild(b);
    }
    box.hidden = false;
  }

  function renderWidget(w) {
    var card = document.getElementById(w.id);
    if (!card || w.type === "text") { if (card) card.setAttribute("data-state", "ready"); return; }
    if (w.type === "kpi") { drawKpi(w, card); card.setAttribute("data-state", "ready"); return; }
    var plot = card.querySelector(".plot"), toggle = card.querySelector(".tbl-toggle"), wrap = card.querySelector(".tablewrap");
    var fallback = card.querySelector(".fallback");
    if (fallback) fallback.hidden = true;
    var all = rendered[w.id] || (rendered[w.id] = unpack(w.data));
    var rows = applyFilters(w, all, state);
    var sec = sectionOf(card), pick = sec ? sectionPick[sec.id] : null;
    var nar = card.querySelector(".narrow");
    if (pick) {
      var nr = narrowRows(rows, pick);
      rows = nr.rows;
      if (!nar) { nar = el("p", { class: "note narrow" }); card.appendChild(nar); }
      nar.textContent = nr.applied ? "Showing " + pick + " only." : "Not narrowed to " + pick + ": this chart has no rows for it.";
    } else if (nar) nar.remove();
    if (w.opts && w.opts.local) {  // the in-card selector narrows this widget only
      var lv = localValue(w);
      rows = rows.filter(function (r) { return String(r[w.opts.local]) === String(lv); });
      var sw = card.querySelector(".so-what");
      if (sw && localSummary(w)) sw.textContent = localSummary(w);
      // the title is the finding for the default pick; another pick gets its own title, never a stale one
      var th = card.querySelector("h3");
      if (th) {
        if (card._title0 === undefined) card._title0 = th.textContent;
        th.textContent = String(lv) === String(w.opts.selected) ? card._title0 : localTitle(w, lv) || card._title0;
      }
    }
    var showTable = w.type === "table" || (toggle && toggle.getAttribute("aria-pressed") === "true");
    clear(plot);
    plot._drawn = null;
    plot.style.minHeight = ""; plot.style.height = "";
    var lg = card.querySelector(".legend"); if (lg) { clear(lg); lg.hidden = true; }
    var unaffected = activeFilters().filter(function (f) { return !filterApplies(w, f.key); });
    var partial = card.querySelector(".partial");
    if (unaffected.length) {
      if (!partial) { partial = el("p", { class: "note partial" }); card.appendChild(partial); }
      partial.textContent = "Not filtered by " + unaffected.map(function (f) { return f.label; }).join(", ") + ": this widget's data has no such column.";
    } else if (partial) partial.remove();
    if (!all.length) {
      plot.hidden = true; wrap.hidden = true; if (toggle) toggle.hidden = true;
      setState(card, "empty", "No rows in this widget's data file, so there is nothing to draw.");
      return;
    }
    if (!rows.length) {
      plot.hidden = true; wrap.hidden = true; if (toggle) toggle.hidden = true;
      setState(card, "empty", "No rows match the current filters.", true);
      return;
    }
    setState(card, "ready", "");
    if (toggle) toggle.hidden = false;
    try { renderTable(w, card, rows); } catch (e) { /* the static table stays */ }
    if (w.type === "table") { wrap.hidden = false; plot.hidden = true; return; }
    wrap.hidden = !showTable;
    plot.hidden = showTable;
    if (showTable) return;
    try {
      var ok = DRAW[w.type](w, card, plot, rows);
      // the legend is filled during the draw and can shrink the plot it was measured in: measure again
      if (ok !== false && plot._drawn && plot._drawn !== plot.clientWidth + "x" + plot.clientHeight) {
        clear(plot);
        ok = DRAW[w.type](w, card, plot, rows);
      }
      if (ok === false) {
        plot.hidden = true; wrap.hidden = false;
        setState(card, "empty", "No value to show for the current filters.", activeFilters().length > 0);
      }
    } catch (e) {
      clear(plot);
      plot.hidden = true; wrap.hidden = false;
      if (toggle) toggle.hidden = true;
      setState(card, "error", "This chart couldn't be drawn (" + (e && e.message ? e.message : "unknown error") + "). The table below has the values.");
      if (root.console) root.console.error(e);
    }
  }

  function renderAll() {
    payload.widgets.forEach(renderWidget);
    var act = activeFilters();
    var status = document.querySelector(".filter-status");
    if (!status) return;
    if (!act.length) { status.hidden = true; status.textContent = ""; return; }
    var parts = act.map(function (f) {
      var n = payload.widgets.filter(function (w) { return w.type !== "text" && filterApplies(w, f.key); }).length;
      var v = state[f.key];
      var desc = typeof v === "string" ? v : ((v.from || "start") + " to " + (v.to || "end"));
      return f.label + ": " + desc + " (applies to " + n + " of " + payload.widgets.filter(function (w) { return w.type !== "text"; }).length + " widgets)";
    });
    status.textContent = "Filtered by " + parts.join("; ") + ".";
    status.hidden = false;
  }

  // ---------- filters ----------
  function clearFilters() {
    state = {};
    var form = document.querySelector(".filters");
    if (form) {
      form.querySelectorAll("select,input").forEach(function (n) { n.value = ""; n.classList.remove("active"); });
    }
    renderAll();
  }

  function addDays(iso, days) {
    var d = new Date(iso + "T00:00:00Z");
    d.setUTCDate(d.getUTCDate() + days);
    return d.toISOString().slice(0, 10);
  }

  function buildFilters() {
    var form = document.querySelector(".filters");
    if (!form || !payload.filters.length) return;
    payload.filters.forEach(function (f) {
      if (f.type === "date") {
        if (!f.min) return;
        var anchor = payload.as_of || f.max;
        var preset = el("select", { "aria-label": f.label + " range" });
        [["", "All dates"], ["90", "Last 90 days"], ["365", "Last 12 months"], ["q", "This quarter"], ["ytd", "Year to date"]].forEach(function (p) {
          preset.appendChild(el("option", { value: p[0] }, p[1]));
        });
        var lp = el("label", null, f.label); lp.appendChild(preset); form.appendChild(lp);
        var from = el("input", { type: "date", min: f.min, max: f.max });
        var to = el("input", { type: "date", min: f.min, max: f.max });
        var lf = el("label", null, "From"); lf.appendChild(from); form.appendChild(lf);
        var lt = el("label", null, "To"); lt.appendChild(to); form.appendChild(lt);
        var apply = function () {
          state[f.key] = { from: from.value || null, to: to.value || null };
          [from, to].forEach(function (n) { n.classList.toggle("active", !!n.value); });
          renderAll();
        };
        preset.addEventListener("change", function () {
          var v = preset.value;
          if (!v) { from.value = ""; to.value = ""; }
          else if (v === "q") { var mo = Number(anchor.slice(5, 7)); var qs = Math.floor((mo - 1) / 3) * 3 + 1; from.value = anchor.slice(0, 4) + "-" + (qs < 10 ? "0" : "") + qs + "-01"; to.value = anchor; }
          else if (v === "ytd") { from.value = anchor.slice(0, 4) + "-01-01"; to.value = anchor; }
          else { from.value = addDays(anchor, -Number(v) + 1); to.value = anchor; }
          preset.classList.toggle("active", !!v);
          apply();
        });
        from.addEventListener("change", function () { preset.value = ""; apply(); });
        to.addEventListener("change", function () { preset.value = ""; apply(); });
      } else {
        var sel = el("select");
        sel.appendChild(el("option", { value: "" }, "All"));
        f.values.forEach(function (v) { sel.appendChild(el("option", { value: v }, v)); });
        var l = el("label", null, f.label); l.appendChild(sel); form.appendChild(l);
        sel.addEventListener("change", function () {
          state[f.key] = sel.value;
          sel.classList.toggle("active", !!sel.value);
          renderAll();
        });
      }
    });
    var reset = el("button", { type: "button" }, "Clear filters");
    reset.addEventListener("click", clearFilters);
    form.appendChild(reset);
    form.hidden = false;
  }

  // ---------- theme toggle: auto -> light -> dark ----------
  function initTheme() {
    var b = document.querySelector(".theme-toggle");
    if (!b) return;
    var modes = ["auto", "light", "dark"], cur = document.documentElement.getAttribute("data-theme") || "auto";
    try { cur = root.localStorage.getItem("revops-dash-theme") || cur; } catch (e) { /* keep the page's own setting */ }
    function apply(mode) {
      cur = mode;
      if (mode === "auto") document.documentElement.removeAttribute("data-theme");
      else document.documentElement.setAttribute("data-theme", mode);
      b.textContent = "Theme: " + mode;
      b.setAttribute("aria-label", "Colour theme: " + (mode === "auto" ? "automatic" : mode) + ". Change theme");
      try { root.localStorage.setItem("revops-dash-theme", mode); } catch (e) { /* file:// may block storage */ }
    }
    if (modes.indexOf(cur) < 0) cur = "auto";
    apply(cur);
    b.addEventListener("click", function () { apply(modes[(modes.indexOf(cur) + 1) % modes.length]); });
    b.hidden = false;
  }

  // ---------- boot ----------
  function boot() {
    document.documentElement.classList.add("js");
    payload.widgets.forEach(function (w) {
      widgetsById[w.id] = w;
      var card = document.getElementById(w.id);
      if (!card) return;
      var plot = card.querySelector(".plot");
      if (plot) {
        var live = el("p", { class: "sr sr-live", "aria-live": "polite" });
        card.appendChild(live);
      }
      var local = card.querySelector(".local");
      if (local) {
        local.hidden = false;
        local.querySelector("select").addEventListener("change", function () { renderWidget(w); });
      }
      var toggle = card.querySelector(".tbl-toggle");
      if (toggle) toggle.addEventListener("click", function () {
        toggle.setAttribute("aria-pressed", toggle.getAttribute("aria-pressed") === "true" ? "false" : "true");
        renderWidget(w);
      });
    });
    initTheme();
    buildFilters();
    // settle the layout before measuring: the no-JS tables come out of the flow first, then every chart is drawn
    payload.widgets.forEach(function (w) {
      var card = document.getElementById(w.id);
      if (!card || w.type === "table" || w.type === "text") return;
      card.querySelectorAll(".tablewrap,.fallback").forEach(function (n) { n.hidden = true; });
    });
    renderAll();
    if (root.ResizeObserver) {
      var pending = null, stale = {};
      var ro = new ResizeObserver(function (entries) {
        entries.forEach(function (e) {
          var plot = e.target, id = plot.closest(".w").id;
          if (plot.hidden || !plot._drawn) return;
          if (plot._drawn !== plot.clientWidth + "x" + plot.clientHeight) stale[id] = true;
        });
        if (!Object.keys(stale).length) return;
        clearTimeout(pending);
        pending = setTimeout(function () {
          var ids = Object.keys(stale); stale = {};
          ids.forEach(function (id) { if (widgetsById[id]) renderWidget(widgetsById[id]); });
        }, 100);
      });
      document.querySelectorAll(".w .plot").forEach(function (p) { ro.observe(p); });
    }
    document.querySelectorAll("details.more").forEach(function (d) {
      d.addEventListener("toggle", function () {
        if (d.open) d.querySelectorAll(".w").forEach(function (card) { if (widgetsById[card.id]) renderWidget(widgetsById[card.id]); });
      });
    });
    root.addEventListener("beforeprint", function () {
      document.querySelectorAll("details.more").forEach(function (d) { d.open = true; });
      payload.widgets.forEach(renderWidget);
    });
    var hintTimer = null;
    root.addEventListener("resize", function () {
      clearTimeout(hintTimer);
      hintTimer = setTimeout(function () { document.querySelectorAll(".tablewrap").forEach(scrollHint); }, 100);
    });
  }

  boot();
})(this);

(() => {
  "use strict";

  const DIACRITICS_MAP = {
    ą: "a", ć: "c", ę: "e", ł: "l", ń: "n", ó: "o", ś: "s", ź: "z", ż: "z",
    Ą: "a", Ć: "c", Ę: "e", Ł: "l", Ń: "n", Ó: "o", Ś: "s", Ź: "z", Ż: "z",
  };

  function normalize(text) {
    return (text || "")
      .toLowerCase()
      .replace(/[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]/g, (ch) => DIACRITICS_MAP[ch] || ch)
      .trim();
  }

  // Strips leading street-type words so "ul. Konopnickiej" and "Konopnickiej"
  // are treated the same way when matching.
  function stripPrefix(text) {
    return text.replace(/^\s*(ul\.|al\.|os\.|pl\.|rondo|bulwar|wybrzeże)\s*/i, "");
  }

  const state = {
    streets: [],                // [{ name, search, file, entries }]
    shardCache: new Map(),      // file -> Promise<street shard>
    activeIndex: -1,
    currentMatches: [],
    places: {},                 // id -> district / former-village story (data/places.json)
  };

  const streetInput = document.getElementById("street-input");
  const numberInput = document.getElementById("number-input");
  const listbox = document.getElementById("street-listbox");
  const form = document.getElementById("search-form");
  const resultsEl = document.getElementById("results");

  // Every value from the data files goes through esc() before it is put
  // into HTML. Wikidata and OSM are open to public editing.
  function esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));
  }

  async function loadData() {
    const places = fetch("data/places.json")
      .then((r) => (r.ok ? r.json() : {}))
      .catch(() => ({}));
    state.streets = await fetch("data/streets.json").then((r) => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json();
    });
    state.places = await places;
  }

  function loadShard(file) {
    if (!state.shardCache.has(file)) {
      const p = fetch(`data/streets/${encodeURIComponent(file)}.json`).then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      });
      p.catch(() => state.shardCache.delete(file));
      state.shardCache.set(file, p);
    }
    return state.shardCache.get(file);
  }

  // ---------------------------------------------------------------
  // Autocomplete
  // ---------------------------------------------------------------
  function getMatches(query) {
    const q = normalize(stripPrefix(query));
    if (!q) return [];

    const starts = [];
    const contains = [];
    for (const s of state.streets) {
      if (s.search.startsWith(q)) starts.push(s);
      else if (s.search.includes(q)) contains.push(s);
    }
    // Shorter names first, so "florian" offers "Floriańska" before
    // "Floriana Kotowskiego".
    starts.sort((a, b) => a.name.length - b.name.length);
    return [...starts, ...contains].slice(0, 8);
  }

  function highlight(name, query) {
    const q = stripPrefix(query).trim();
    if (!q) return name;
    const idx = normalize(name).indexOf(normalize(q));
    if (idx === -1) return name;
    return (
      name.slice(0, idx) +
      "<mark>" + name.slice(idx, idx + q.length) + "</mark>" +
      name.slice(idx + q.length)
    );
  }

  function renderDropdown(matches, query) {
    listbox.innerHTML = "";
    state.activeIndex = -1;
    state.currentMatches = matches;

    if (matches.length === 0) {
      listbox.hidden = true;
      streetInput.setAttribute("aria-expanded", "false");
      return;
    }

    matches.forEach((s, i) => {
      const li = document.createElement("li");
      li.setAttribute("role", "option");
      li.id = `street-option-${i}`;
      li.innerHTML = highlight(esc(s.name), esc(query));
      li.addEventListener("mousedown", (e) => {
        e.preventDefault();
        selectStreet(s.name);
      });
      listbox.appendChild(li);
    });

    listbox.hidden = false;
    streetInput.setAttribute("aria-expanded", "true");
  }

  function selectStreet(name) {
    streetInput.value = name;
    listbox.hidden = true;
    streetInput.setAttribute("aria-expanded", "false");
    numberInput.focus();
  }

  streetInput.addEventListener("input", () => {
    renderDropdown(getMatches(streetInput.value), streetInput.value);
  });

  streetInput.addEventListener("keydown", (e) => {
    if (listbox.hidden) return;
    const items = listbox.querySelectorAll("li");

    if (e.key === "ArrowDown") {
      e.preventDefault();
      state.activeIndex = (state.activeIndex + 1) % items.length;
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      state.activeIndex = (state.activeIndex - 1 + items.length) % items.length;
    } else if (e.key === "Enter" && state.activeIndex >= 0) {
      e.preventDefault();
      selectStreet(state.currentMatches[state.activeIndex].name);
      return;
    } else if (e.key === "Escape") {
      listbox.hidden = true;
      return;
    } else {
      return;
    }

    items.forEach((li, i) => li.classList.toggle("active", i === state.activeIndex));
    items[state.activeIndex]?.scrollIntoView({ block: "nearest" });
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".field-street")) listbox.hidden = true;
  });

  // ---------------------------------------------------------------
  // Search + results
  // ---------------------------------------------------------------
  const OSM_BUILDING_TYPES = {
    apartments: "budynek wielorodzinny", house: "dom jednorodzinny",
    detached: "dom wolnostojący", residential: "budynek mieszkalny",
    semidetached_house: "bliźniak", terrace: "zabudowa szeregowa",
    retail: "budynek handlowy", commercial: "budynek usługowy", office: "biurowiec",
    church: "kościół", chapel: "kaplica", school: "szkoła", university: "budynek uczelni",
    hospital: "szpital", kindergarten: "przedszkole", hotel: "hotel",
    industrial: "budynek przemysłowy", warehouse: "magazyn", public: "budynek publiczny",
    civic: "budynek użyteczności publicznej", construction: "budynek w budowie",
    garage: "garaż", garages: "garaże", train_station: "dworzec", farm: "zabudowa gospodarska",
    monastery: "klasztor", college: "szkoła", dormitory: "akademik", service: "budynek techniczny",
  };

  const SOURCE_LABELS = {
    "Gminna Ewidencja Zabytków Miasta Krakowa": "Gminna Ewidencja Zabytków",
    Wikidata: "Wikidata",
  };

  function resolveStreet(rawInput) {
    const q = normalize(stripPrefix(rawInput));
    if (!q) return null;

    const exact = state.streets.find((s) => s.search === q);
    if (exact) return exact;

    // Fall back to a unique match, so an entry that was never picked from
    // the dropdown can still resolve.
    const starts = state.streets.filter((s) => s.search.startsWith(q));
    if (starts.length === 1) return starts[0];
    const contains = state.streets.filter((s) => s.search.includes(q));
    if (contains.length === 1) return contains[0];

    return null;
  }

  function normalizeNumber(raw) {
    return normalize(raw)
      .replace(/\s*([-/])\s*/g, "-")
      .replace(/(\d)\s+([a-z])\b/g, "$1$2")
      .replace(/\s+/g, "");
  }

  // Polish plural: 1 wpis, 2-4 wpisy (but 12-14 wpisów), 5+ wpisów.
  function pluralWpis(n) {
    if (n === 1) return "wpis";
    const d = n % 10, t = n % 100;
    return d >= 2 && d <= 4 && !(t >= 12 && t <= 14) ? "wpisy" : "wpisów";
  }

  // "Did you mean no. X?" line with a link that runs that search.
  function suggestNumber(shard, number, target) {
    const p = document.createElement("p");
    p.className = "hint";
    p.innerHTML = `Ewidencja zabytków podaje pod nr ${esc(number)} obiekt, który według źródeł stoi pod nr ${esc(target)}.
      <a href="#" class="goto-number">Zobacz ${esc(shard.name)} ${esc(target)}</a>.`;
    p.querySelector("a").addEventListener("click", (ev) => {
      ev.preventDefault();
      numberInput.value = target;
      form.requestSubmit();
    });
    return p;
  }

  function capitalize(text) {
    return text ? text.charAt(0).toUpperCase() + text.slice(1) : text;
  }

  // The known number on the same street closest to the one typed, used
  // when a number is missing from OSM (e.g. a new block).
  function nearestKnownNumber(shard, num) {
    const n = parseInt(num, 10);
    if (Number.isNaN(n)) return null;
    let best = null;
    for (const [k, slot] of Object.entries(shard.numbers)) {
      if (!slot.lat) continue;
      const kn = parseInt(k, 10);
      if (Number.isNaN(kn)) continue;
      const d = Math.abs(kn - n);
      if (d <= 6 && (!best || d < best.d)) best = { k, slot, d };
    }
    return best;
  }

  function mapLink(lat, lon) {
    return `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=19/${lat}/${lon}`;
  }

  function commonsLink(file) {
    return `https://commons.wikimedia.org/wiki/File:${encodeURIComponent(file.replace(/ /g, "_"))}`;
  }

  const ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
    "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII"];

  function districtName(num, name) {
    return `${ROMAN[num] || num} ${name}`;
  }

  function extLink(url, text) {
    return `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(text)}</a>`;
  }

  function yearSpan(n) {
    if (n.from && n.to) return `${n.from}–${n.to}`;
    if (n.from) return `od ${n.from}`;
    if (n.to) return `do ${n.to}`;
    return "";
  }

  // "O ulicy": facts about the street name, written as short sentences from
  // structured data (Wikidata, OSM). No Wikipedia text is copied; the
  // article is linked instead.
  function storyBlock(shard) {
    const st = shard.story || {};
    const parts = [];
    const sources = new Set();

    const patrons = st.named_after || [];
    // patrons matched by the street's name (scripts/sources/match_street_patrons*.py)
    const isMatch = (v) => v.startsWith("name-match") || v === "editor-match";
    if (patrons.length) {
      const people = patrons.filter((p) => p.person);
      const byName = patrons.some((p) => (p.via || []).some(isMatch));
      const label = people.length === patrons.length
        ? (patrons.length > 1 ? "Patroni ulicy" : "Patron ulicy")
        : people.length ? "Nazwa ulicy upamiętnia"
          : byName ? "Nazwa ulicy nawiązuje do" : "Nazwa ulicy pochodzi od";
      const items = patrons.map((p) => {
        const name = p.wikipedia ? extLink(p.wikipedia, p.label) : esc(p.label);
        const years = p.years && !/\d{4}/.test(p.description || "") ? ` (${esc(p.years)})` : "";
        const desc = p.description ? ` — ${esc(p.description)}` : "";
        (p.via || []).forEach((v) => sources.add(v === "osm" ? "OpenStreetMap (name:etymology)"
          : isMatch(v) ? "Wikidane (dopasowanie po nazwie ulicy)" : "Wikidane"));
        if (!(p.via || []).some(isMatch)) sources.add("Wikidane");
        return `${name}${years}${desc}`;
      });
      const matchNote = byName && st.patron_status !== "verified"
        ? ` <span class="ai-note">(dopasowanie po nazwie ulicy przygotowane automatycznie lub przez AI, niezweryfikowane)</span>` : "";
      parts.push(`<p>${esc(label)}: ${items.join("; ")}.${matchNote}</p>`);
    }

    if (st.names && st.names.length) {
      const hist = st.names.map((n) => {
        const span = yearSpan(n);
        return `${esc(n.name)}${span ? ` (${esc(span)})` : ""}`;
      });
      parts.push(`<p>Historia nazwy: ${hist.join(", ")}.</p>`);
      sources.add("Wikidane");
    }

    // Former names gathered from historians (Tomkowicz 1926 …) and the
    // Wikipedia street article: each name cites its numbered source.
    let historyHtml = "";
    if (st.history && st.history.length && st.history_sources) {
      const hs = st.history_sources;
      const items = st.history.map((n) => {
        const span = yearSpan(n);
        const when = [span, n.note].filter(Boolean).join(", ");
        const ref = Number.isInteger(n.source) && hs[n.source - 1] ? ` [${n.source}]` : "";
        return `${esc(n.name)}${when ? ` (${esc(when)})` : ""}${esc(ref)}`;
      });
      const refs = hs.map((s, i) => `<li>${extLink(s.url, s.title)}</li>`).join("");
      const label = st.history_status === "verified" ? ""
        : ` <span class="ai-note">(zestawienie przygotowane przez AI na podstawie podanych źródeł, niezweryfikowane)</span>`;
      historyHtml = `<p>Dawne nazwy w źródłach historycznych: ${items.join("; ")}.${label}</p>
        <ol class="sources">${refs}</ol>`;
      parts.push(historyHtml);
      sources.add("źródła ponumerowane powyżej");
    }

    if (st.old_names && st.old_names.length) {
      parts.push(`<p>${st.old_names.length > 1 ? "Dawne nazwy" : "Dawna nazwa"}: ${st.old_names.map(esc).join(", ")}.</p>`);
      sources.add("OpenStreetMap (old_name)");
    }

    if (st.districts && st.districts.length && shard.districts) {
      const names = st.districts.map((n) => districtName(n, shard.districts[n] || ""));
      parts.push(`<p>${names.length > 1 ? "Dzielnice" : "Dzielnica"}: ${names.map(esc).join(", ")}.</p>`);
      sources.add("OpenStreetMap (granice dzielnic)");
    }

    if (st.municipalities && st.municipalities.length) {
      parts.push(`<p>${st.districts && st.districts.length ? "Część adresów leży poza Krakowem" : "Poza Krakowem"}: ${st.municipalities.map(esc).join(", ")}.</p>`);
      sources.add("OpenStreetMap (granice gmin)");
    }

    const links = [];
    if (st.wikipedia) links.push(extLink(st.wikipedia, "Artykuł o ulicy w Wikipedii"));
    if (st.wikidata) links.push(extLink(`https://www.wikidata.org/wiki/${st.wikidata}`, "Wikidane"));
    if (st.wikipedia) sources.add("Wikipedia (link)");

    if (!parts.length && !links.length) return "";
    return `
      <section class="street-story">
        <h4>O ulicy ${esc(shard.name)}</h4>
        ${parts.join("")}
        ${links.length ? `<p class="links">${links.join(" · ")}</p>` : ""}
        <p class="source">Źródła: ${esc([...sources].join(", "))}</p>
      </section>`;
  }

  function prependStory(shard) {
    const html = storyBlock(shard);
    if (!html) return;
    const wrap = document.createElement("div");
    wrap.innerHTML = html;
    resultsEl.prepend(wrap.firstElementChild);
  }

  // AI-researched text: always in its own clearly labelled block, with the
  // numbered sources it cites. Never mixed with register data.
  function aiBlock(e) {
    if (!e.ai_description || !e.ai_sources || !e.ai_sources.length) return "";
    const n = e.ai_sources.length;
    const text = esc(e.ai_description).replace(/\s*\[(\d+(?:\s*,\s*\d+)*)\]/g, (m, nums) => {
      const refs = nums.split(",").map((x) => parseInt(x, 10)).filter((x) => x >= 1 && x <= n);
      if (!refs.length) return "";
      return "<sup>" + refs.map((r) => `<a href="${esc(e.ai_sources[r - 1].url)}" target="_blank" rel="noopener" title="${esc(e.ai_sources[r - 1].title)}">[${r}]</a>`).join("") + "</sup>";
    });
    const list = e.ai_sources.map((src) => `<li>${extLink(src.url, src.title || src.url)}</li>`).join("");
    // Approved by the site owner: a normal description, no AI label.
    if (e.ai_approved) {
      return `
      <section class="description-block">
        <p>${text}</p>
        <ol class="sources-list">${list}</ol>
      </section>`;
    }
    return `
      <section class="ai-draft">
        <p class="ai-label">Opis przygotowany przez AI — niezweryfikowany</p>
        <p>${text}</p>
        <ol>${list}</ol>
        <p class="ai-note">Tekst napisał model AI na podstawie powyższych źródeł; osobny automatyczny
        weryfikator sprawdził każde zdanie ze źródłem, ale nie sprawdził go jeszcze człowiek.
        To nie są dane z rejestru zabytków${e.ai_researched_at ? ` (opracowano ${esc(e.ai_researched_at.split("-").reverse().join("."))})` : ""}.</p>
      </section>`;
  }

  // Medium photo from Wikimedia Commons, always with author and licence
  // (required by the CC licences). Only https URLs from the data are used.
  function photoBlock(e) {
    const p = e.photo;
    if (!p || !/^https:\/\//.test(p.thumb || "")) return "";
    const lic = p.license_url && /^https?:\/\//.test(p.license_url) ? extLink(p.license_url, p.license) : esc(p.license);
    const alt = `${e.name || e.type_and_name || "Budynek"}, ${e.address_raw || ""}`;
    return `
      <figure class="photo">
        <img src="${esc(p.thumb)}" width="${esc(p.width)}" height="${esc(p.height)}" loading="lazy" decoding="async" alt="${esc(alt)}">
        <figcaption>Fot. ${esc(p.author)}, ${lic}, ${p.page ? extLink(p.page, "Wikimedia Commons") : "Wikimedia Commons"}</figcaption>
      </figure>`;
  }

  function entryCard(e) {
    const card = document.createElement("article");
    card.className = "result-card";

    const districtLine = e.district_name ? `Dzielnica ${districtName(e.district_number, e.district_name)}` : "";
    const title = capitalize(e.name || e.type_and_name || "Budynek bez opisu typu");
    const subtitle = e.name && e.type_and_name && normalize(e.name) !== normalize(e.type_and_name)
      ? e.type_and_name : "";
    const author = e.author || (e.author_wikidata ? `${e.author_wikidata} (wg Wikidanych)` : "");

    const links = [];
    if (e.wikipedia) links.push(`<a href="${esc(e.wikipedia)}" target="_blank" rel="noopener">Artykuł w Wikipedii</a>`);
    if (e.image && !e.photo) links.push(`<a href="${esc(commonsLink(e.image))}" target="_blank" rel="noopener">Zdjęcie (Wikimedia Commons)</a>`);
    if (e.lat) links.push(`<a href="${esc(mapLink(e.lat, e.lon))}" target="_blank" rel="noopener">Na mapie</a>`);
    if (e.wikidata) links.push(`<a href="https://www.wikidata.org/wiki/${esc(e.wikidata)}" target="_blank" rel="noopener">Wikidane</a>`);
    if (e.nid_url) links.push(extLink(e.nid_url, "Karta w rejestrze zabytków (zabytek.pl)"));

    const sources = [SOURCE_LABELS[e.source] || e.source];
    if (e.wikidata && e.source !== "Wikidata") sources.push("Wikidane");
    if (e.nid_name) sources.push("Rejestr zabytków NID");
    if (e.district_source === "OpenStreetMap") sources.push("dzielnica: OpenStreetMap");
    if (e.photo) sources.push("zdjęcie: Wikimedia Commons");
    const nidName = e.nid_name && ![title, subtitle, e.type_and_name].some((t) => normalize(t) === normalize(e.nid_name))
      ? e.nid_name : "";
    const nidDate = /^\d{4}-\d{2}-\d{2}$/.test(e.nid_register_date || "")
      ? e.nid_register_date.split("-").reverse().join(".") : (e.nid_register_date || "");

    card.innerHTML = `
      ${districtLine ? `<div class="tag">${esc(districtLine)}</div>` : ""}
      <h3>${esc(title)}</h3>
      ${subtitle ? `<p class="subtitle">${esc(subtitle)}</p>` : ""}
      <p class="address">${esc(e.address_raw)}</p>
      ${e.correction ? `<p class="subtitle">Numer poprawiony: w ewidencji zabytków nr ${esc(e.correction.from)}, według źródeł nr ${esc(e.correction.to)} (${(e.correction.sources || []).map((src) => extLink(src.url, src.title)).join(", ")}).</p>` : ""}
      ${photoBlock(e)}
      ${e.wd_description ? `<p class="description">${esc(e.wd_description)}</p>` : ""}
      <dl class="meta-grid">
        ${e.dating ? `<dt>Datowanie</dt><dd>${esc(e.dating)}</dd>` : ""}
        ${author ? `<dt>Autor</dt><dd>${esc(author)}</dd>` : ""}
        ${e.styles ? `<dt>Styl</dt><dd>${esc(e.styles.join(", "))}</dd>` : ""}
        ${!e.styles && e.nid_style ? `<dt>Styl</dt><dd>${esc(e.nid_style)} (wg NID)</dd>` : ""}
        ${nidName ? `<dt>Nazwa w rejestrze</dt><dd>${esc(nidName)}</dd>` : ""}
        ${nidDate ? `<dt>Wpis do rejestru</dt><dd>${esc(nidDate)} (wg NID)</dd>` : ""}
        ${e.alt_address ? `<dt>Adres narożny</dt><dd>${esc(e.alt_address)}</dd>` : ""}
      </dl>
      ${e.register_number
        ? `<div class="badge-protected">Zabytek w rejestrze — nr ${esc(e.register_number)}</div>`
        : e.nid_register ? `<div class="badge-protected">Zabytek w rejestrze — ${esc(e.nid_register)}</div>` : ""}
      ${links.length ? `<p class="links">${links.join(" · ")}</p>` : ""}
      <p class="source">Źródło: ${esc(sources.join(", "))}</p>
      ${aiBlock(e)}
    `;
    return card;
  }

  function districtBlock(slot, shard) {
    if (!slot.lat) return "";
    if (slot.district && shard.districts && shard.districts[slot.district]) {
      return `<p class="district-line">Dzielnica ${esc(districtName(slot.district, shard.districts[slot.district]))}</p>
        <p class="source">Źródło: granice dzielnic z OpenStreetMap</p>`;
    }
    if (slot.municipality) {
      return `<p class="district-line">Adres leży poza Krakowem: ${esc(slot.municipality)} (ma krakowski kod pocztowy).</p>
        <p class="source">Źródło: granice gmin z OpenStreetMap</p>`;
    }
    return `<p class="district-line">Adres leży poza granicami dzielnic Krakowa (punkt na granicy lub poza mapą gmin).</p>
      <p class="source">Źródło: granice dzielnic z OpenStreetMap</p>`;
  }

  function osmFactsBlock(slot) {
    const rows = [];
    if (slot.name) rows.push(["Nazwa", slot.name]);
    if (slot.building && OSM_BUILDING_TYPES[slot.building]) rows.push(["Typ budynku", OSM_BUILDING_TYPES[slot.building]]);
    if (slot.levels) rows.push(["Kondygnacje", slot.levels]);
    if (slot.start_date) rows.push(["Rok budowy", slot.start_date]);
    if (slot.architect) rows.push(["Architekt", slot.architect]);
    if (!rows.length && !slot.lat) return "";
    return `
      <dl class="meta-grid">
        ${rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("")}
      </dl>
      ${slot.lat ? `<p class="links"><a href="${esc(mapLink(slot.lat, slot.lon))}" target="_blank" rel="noopener">Na mapie</a></p>` : ""}
      ${rows.length ? `<p class="source">Źródło: OpenStreetMap</p>` : ""}`;
  }

  // "Who lived here": residents and businesses recorded at this address in
  // an old address book; every name was checked on the page image.
  // "Dzielnica i okolica": a short story of the dzielnica and of the former
  // village / quarter nearest to the address in the same district.
  function placeBlock(slot) {
    if (!slot.district) return "";
    const district = state.places[`dzielnica-${String(slot.district).padStart(2, "0")}`];
    const village = slot.place ? state.places[slot.place] : null;
    if (!district && !village) return "";
    const refs = [];
    const para = (story, heading) => {
      const base = refs.length;
      (story.sources || []).forEach((s) => refs.push(s));
      const text = esc(story.text).replace(/\[(\d+(?:,\s*\d+)*)\]/g,
        (m, nums) => `[${nums.split(",").map((n) => base + Number(n.trim())).join(", ")}]`);
      return `<p><strong>${esc(heading)}.</strong> ${text}</p>`;
    };
    const parts = [];
    if (district) parts.push(para(district, `Dzielnica ${district.name}`));
    if (village && village.name !== (district && district.name)) parts.push(para(village, `W rejonie: ${village.name}`));
    const unverified = [district, village].some((x) => x && x.status !== "verified");
    const label = unverified
      ? ` <span class="ai-note">(opis przygotowany przez AI na podstawie podanych źródeł, niezweryfikowany)</span>` : "";
    const sources = refs.map((s) => `<li>${extLink(s.url, s.title)}</li>`).join("");
    return `
      <section class="residents place-story">
        <h4>Dzielnica i okolica</h4>
        ${parts.join("")}
        <p class="source">„W rejonie” = najbliższa dawna wieś lub część miasta w tej samej dzielnicy (według OpenStreetMap).${label}</p>
        <ol class="sources">${sources}</ol>
      </section>`;
  }

  // "Dawni właściciele": owners from old owner lists (1884, 1913), each row
  // read twice from the page image; numbered sources = the book pages.
  function ownersBlock(slot) {
    const list = slot.owners;
    if (!list || !list.length) return "";
    const refs = [];
    const refIndex = new Map();
    const items = list.map((o) => {
      const key = o.source.url;
      if (!refIndex.has(key)) {
        refs.push(o.source);
        refIndex.set(key, refs.length);
      }
      const lc = o.old_number ? ` <span class="hint">(l. hip. ${esc(o.old_number)})</span>` : "";
      return `<li><strong>${esc(o.year)}:</strong> ${esc(o.owner)}${lc} [${refIndex.get(key)}]</li>`;
    }).join("");
    const unverified = list.some((o) => o.status !== "verified");
    const label = unverified
      ? ` <span class="ai-note">(odczytane przez AI dwukrotnie z obrazu strony, niezweryfikowane)</span>` : "";
    const sources = refs.map((s) => `<li>${extLink(s.url, s.title)}</li>`).join("");
    return `
      <section class="residents owners">
        <h4>Dawni właściciele</h4>
        <ul>${items}</ul>
        <p class="source">Numer domu i nazwisko według spisu właścicieli z danego roku.${label}</p>
        <ol class="sources">${sources}</ol>
      </section>`;
  }

  function residentsBlock(slot) {
    const r = slot.residents;
    if (!r || !r.entries || !r.entries.length) return "";
    const items = r.entries.map((p) => `<li>${esc(p.name)}${p.occupation ? ` — ${esc(p.occupation)}` : ""}</li>`).join("");
    const refs = (r.sources || []).map((s) => `<li>${extLink(s.url, s.title)}</li>`).join("");
    const label = r.status === "verified" ? ""
      : ` <span class="ai-note">(wypisane przez AI z podanych stron, niezweryfikowane)</span>`;
    return `
      <section class="residents">
        <h4>Mieszkańcy i firmy w ${esc(r.year)} r.</h4>
        <ul>${items}</ul>
        <p class="source">Źródło: Księga adresowa Krakowa ${esc(r.year)}${label}</p>
        <ol class="sources">${refs}</ol>
      </section>`;
  }

  function nearbyBlock(slot, shard) {
    if (!slot.nearby || !slot.nearby.length) return "";
    const items = slot.nearby.map(([pid, dist]) => {
      const p = shard.pois[pid];
      if (!p) return "";
      const label = p.label ? `${p.label}: ` : "";
      const where = p.street ? `, ${p.street} ${p.number || ""}`.trimEnd() : "";
      const dating = p.dating ? ` (${p.dating})` : "";
      const title = p.wikipedia
        ? `<a href="${esc(p.wikipedia)}" target="_blank" rel="noopener">${esc(p.title)}</a>`
        : esc(p.title);
      return `<li><span class="dist">${esc(dist)} m</span> ${esc(label)}${title}${esc(where)}${esc(dating)}</li>`;
    }).join("");
    return `
      <section class="nearby">
        <h4>${slot.nearby[0][1] > 150 ? "Najbliższe ciekawe miejsca (w promieniu 600 m)" : "W pobliżu"}</h4>
        <ul>${items}</ul>
        <p class="source">Źródła: Gminna Ewidencja Zabytków, Wikidane, OpenStreetMap</p>
      </section>`;
  }

  function note(text, cls = "hint") {
    const p = document.createElement("p");
    p.className = cls;
    p.textContent = text;
    return p;
  }

  function renderStreet(shard) {
    resultsEl.innerHTML = "";
    const entries = shard.entries;
    if (!entries.length) {
      resultsEl.innerHTML = `
        <div class="no-result">
          <strong>Przy ul. ${esc(shard.name)} nie mamy jeszcze opisanych budynków.</strong>
          <p>Wpisz numer budynku, aby zobaczyć, co wiemy o samym adresie i jego okolicy.</p>
        </div>`;
      prependStory(shard);
      return;
    }
    resultsEl.appendChild(note(`Znaleziono ${entries.length} ${pluralWpis(entries.length)} przy ul. ${shard.name}` +
      (entries.length > 30 ? " (pokazano pierwsze 30 — wpisz numer budynku, aby zawęzić wyniki)." : ".")));
    entries.slice(0, 30).forEach((e) => resultsEl.appendChild(entryCard(e)));
    prependStory(shard);
  }

  function renderAddress(shard, rawNumber) {
    resultsEl.innerHTML = "";
    const num = normalizeNumber(rawNumber);
    let slot = shard.numbers[num];
    let shownNumber = num;

    // A corner or double building may be listed as "5-7": find it by "5".
    if (!slot) {
      const key = Object.keys(shard.numbers).find((k) => k.split("-").includes(num));
      if (key) { slot = shard.numbers[key]; shownNumber = key; }
    }

    const onlyHint = slot && slot.moved_to && Object.keys(slot).length === 1;
    if (!slot || onlyHint) {
      const similar = Object.keys(shard.numbers)
        .filter((k) => k.startsWith(num.replace(/[a-z]$/, "")) && shard.numbers[k].entries)
        .slice(0, 8);
      const neighbour = nearestKnownNumber(shard, num);
      resultsEl.innerHTML = `
        <div class="no-result">
          <strong>${onlyHint ? `${esc(shard.name)} ${esc(rawNumber)}: nie mamy jeszcze opisu tego budynku.` : `Nie znamy adresu ${esc(shard.name)} ${esc(rawNumber)}.`}</strong>
          <p>${onlyHint ? "Tego numeru nie ma w OpenStreetMap, a obiekt, który ewidencja zabytków przypisuje temu numerowi, według źródeł stoi pod innym numerem." : "Tego numeru nie ma ani w ewidencji zabytków, ani w OpenStreetMap."}
          Sprawdź numer lub <a href="#contact">zgłoś ten adres</a>.</p>
          ${similar.length ? `<p>Opisane adresy o podobnym numerze: ${similar.map((k) => esc(k)).join(", ")}.</p>` : ""}
          ${neighbour && neighbour.slot.nearby ? `<p>Poniżej: ciekawe miejsca w pobliżu sąsiedniego adresu ${esc(shard.name)} ${esc(neighbour.k)}.</p>` : ""}
        </div>`;
      if (onlyHint && shard.numbers[slot.moved_to]) {
        resultsEl.prepend(suggestNumber(shard, num, slot.moved_to));
      }
      if (neighbour) {
        const near = nearbyBlock(neighbour.slot, shard);
        if (near) {
          const wrap = document.createElement("div");
          wrap.innerHTML = near;
          resultsEl.appendChild(wrap.firstElementChild);
        }
      }
      prependStory(shard);
      return;
    }

    // The register lists an object here that sources place at another
    // number: show what we know about this number and suggest the other.
    if (slot.moved_to && shard.numbers[slot.moved_to]) {
      resultsEl.appendChild(suggestNumber(shard, shownNumber, slot.moved_to));
    }

    const byId = new Map(shard.entries.map((e) => [String(e.id), e]));
    const entries = (slot.entries || []).map((id) => byId.get(String(id))).filter(Boolean);

    if (shownNumber !== num) {
      resultsEl.appendChild(note(`Numer ${rawNumber} jest częścią adresu ${shard.name} ${shownNumber}.`));
    }

    if (entries.length) {
      entries.forEach((e) => resultsEl.appendChild(entryCard(e)));
    } else {
      const box = document.createElement("div");
      box.className = "no-result";
      box.innerHTML = `
        <strong>${esc(shard.name)} ${esc(shownNumber)}: nie mamy jeszcze opisu tego budynku.</strong>
        <p>Nie ma go w gminnej ewidencji zabytków ani w Wikidanych. Oto, co wiemy
        o samym budynku i jego okolicy. Znasz jego historię?
        <a href="#contact">Napisz do nas</a>.</p>
        ${districtBlock(slot, shard)}
        ${osmFactsBlock(slot)}`;
      resultsEl.appendChild(box);
    }

    const owners = ownersBlock(slot);
    if (owners) {
      const wrap = document.createElement("div");
      wrap.innerHTML = owners;
      resultsEl.appendChild(wrap.firstElementChild);
    }
    const residents = residentsBlock(slot);
    if (residents) {
      const wrap = document.createElement("div");
      wrap.innerHTML = residents;
      resultsEl.appendChild(wrap.firstElementChild);
    }
    const place = placeBlock(slot);
    if (place) {
      const wrap = document.createElement("div");
      wrap.innerHTML = place;
      resultsEl.appendChild(wrap.firstElementChild);
    }
    const near = nearbyBlock(slot, shard);
    if (near) {
      const wrap = document.createElement("div");
      wrap.innerHTML = near;
      resultsEl.appendChild(wrap.firstElementChild);
    }
    prependStory(shard);
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    listbox.hidden = true;

    const rawStreet = streetInput.value.trim();
    const rawNumber = numberInput.value.trim();

    if (!rawStreet) {
      resultsEl.innerHTML = `<div class="no-result"><strong>Wpisz nazwę ulicy.</strong></div>`;
      return;
    }

    const street = resolveStreet(rawStreet);
    if (!street) {
      resultsEl.innerHTML = `
        <div class="no-result">
          <strong>Nie rozpoznano tej ulicy.</strong>
          <p>Sprawdź pisownię lub wybierz ulicę z podpowiedzi, które pojawiają się
          podczas wpisywania.</p>
        </div>`;
      return;
    }

    resultsEl.innerHTML = `<p class="hint">Wczytywanie…</p>`;
    try {
      const shard = await loadShard(street.file);
      if (rawNumber) renderAddress(shard, rawNumber);
      else renderStreet(shard);
      updateShareUrl(street.name, rawNumber);
    } catch (err) {
      resultsEl.innerHTML = `<div class="no-result"><strong>Nie udało się wczytać danych ulicy.</strong><p>${esc(err.message)}</p></div>`;
    }
  });

  // ---------------------------------------------------------------
  // Contact form (test version: opens the visitor's email client)
  // ---------------------------------------------------------------
  const CONTACT_EMAIL = "contact@krakowhleb.pl";

  document.getElementById("contact-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const name = document.getElementById("contact-name").value.trim();
    const email = document.getElementById("contact-email").value.trim();
    const message = document.getElementById("contact-message").value.trim();

    const body = [
      message,
      "",
      name ? `Od: ${name}` : "",
      email ? `Kontakt zwrotny: ${email}` : "",
    ].filter(Boolean).join("\n");

    const mailto = `mailto:${CONTACT_EMAIL}` +
      `?subject=${encodeURIComponent("Zgłoszenie — Historia Twojego Domu")}` +
      `&body=${encodeURIComponent(body)}`;

    window.location.href = mailto;
  });

  // ---------------------------------------------------------------
  // Shareable links: ?ul=Floriańska&nr=14 (owner decision 2026-12-02)
  // ---------------------------------------------------------------
  function updateShareUrl(streetName, number) {
    if (!window.history || !window.history.replaceState) return;
    const params = new URLSearchParams();
    params.set("ul", streetName);
    if (number) params.set("nr", number);
    const url = `${window.location.pathname}?${params.toString()}${window.location.hash}`;
    try {
      window.history.replaceState(null, "", url);
    } catch (err) {
      // file:// previews and sandboxed frames may refuse; the search still works.
    }
  }

  function searchFromUrl() {
    const params = new URLSearchParams(window.location.search);
    const ul = (params.get("ul") || "").trim();
    if (!ul) return;
    streetInput.value = ul.slice(0, 200);
    numberInput.value = (params.get("nr") || "").trim().slice(0, 20);
    form.requestSubmit();
  }

  loadData().then(searchFromUrl).catch((err) => {
    resultsEl.innerHTML = `<div class="no-result"><strong>Nie udało się wczytać bazy danych.</strong><p>${esc(err.message)}</p></div>`;
  });
})();

// Oberfläche der öffentlichen Seite: Kennzeichensuche oben, Tabelle aller Einträge darunter.
// Die Suchlogik steht in suche.js. Texte aus den Daten kommen nur per textContent auf die Seite, nie als HTML.

(function () {
  "use strict";

  const SCAN = "https://leopard.tu-braunschweig.de/rsc/viewer/dbbs_derivate_00034530/1417-7835.pdf?page=";
  const SCAN_ABSTAND = 10;   // PDF-Seite = Buchseite + 10, an acht Seiten gegen die Textebene geprüft
  const HOECHSTENS = 200;
  const HOECHSTENS_AEHNLICH = 50;
  const HINWEIS_BELEG = "Ein Treffer ist kein Beleg. 59 % der Verlesungen einer Ziffer treffen ein anderes echtes Kennzeichen. " +
    "Vergleiche Ort, Zeit, Fahrzeugart und Bildtext des Fotos.";
  const HINWEIS_LUECKEN = "Kein Eintrag gefunden. Das heißt nicht, dass es das Fahrzeug nicht gab: Dem Buch fehlen ganze Gebiete, " +
    "darunter Erfurt, Halle, Potsdam, Teile des Regierungsbezirks Arnsberg und in Brandenburg (I E) die Nummern 4183 bis 7540. " +
    "374 Einträge stehen ohne Nummer im Buch und sind über das Kennzeichen nicht zu finden.";
  const HINWEIS_WIKIPEDIA = "Die Wikipedia-Links sind automatisch zugeordnet: Vorname, Ort und Beruf stimmen mit dem Artikel überein, " +
    "der Name ist selten. In einer Stichprobe waren 24 von 30 solcher Zuordnungen richtig und 2 falsch. ";
  const KAPITEL_9 = "https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/09_persoenlichkeiten.md";
  const HINWEIS_BEZIRK = "Diesen Bezirk nennt die Übersicht des Buchs nicht. Schilder auf Fotos sind manchmal Startnummern " +
    "oder ausländische Kennzeichen.";

  let eintraege = [], bezirke = {}, fotos = [], fotoZuZeile = new Map(), tabelle = null;

  // ---------- kleine Helfer ----------

  function el(tag, eigenschaften, ...kinder) {
    const knoten = document.createElement(tag);
    for (const [name, wert] of Object.entries(eigenschaften || {})) {
      if (name === "text") knoten.textContent = wert;
      else if (name === "klasse") knoten.className = wert;
      else knoten.setAttribute(name, wert);
    }
    for (const kind of kinder) if (kind != null) knoten.append(kind);
    return knoten;
  }

  const gesetzt = wert => wert !== "" && wert !== "-" && wert != null;
  const sicherLink = url => /^https?:\/\//.test(url) ? url : null;

  function link(text, url) {
    const ziel = sicherLink(url);
    return ziel ? el("a", { href: ziel, text, target: "_blank", rel: "noopener" }) : null;
  }

  const scanLink = seite => link(`Buchseite ${seite} ↗`, SCAN + (Number(seite) + SCAN_ABSTAND));
  const wikiLink = artikel => link("Wikipedia ↗", "https://de.wikipedia.org/wiki/" + encodeURIComponent(artikel.replace(/ /g, "_")));
  // Titel nach dem Namen: "Dr. Graf von" lässt sich nicht sicher vor und zwischen die Namensteile verteilen
  const name = z => [[z.vorname, z.familienname].filter(gesetzt).join(" "), z.titel].filter(gesetzt).join(", ");
  const zahl = n => n.toLocaleString("de-DE");

  // ---------- Suche ----------

  function zeileBeschreiben(zeile, klasse, zusatz) {
    const teile = [
      el("strong", { text: zeile.kennzeichen }), " ",
      el("span", { klasse: "name", text: name(zeile) || "ohne Namen" }),
    ];
    const angaben = [zeile.beruf, zeile.firma, zeile.wohnort].filter(gesetzt);
    if (gesetzt(zeile.gemeinde_heute) && zeile.gemeinde_heute !== zeile.wohnort) angaben.push(`heute ${zeile.gemeinde_heute}`);
    const fahrzeug = Suche.art(zeile.fzg_typ);
    angaben.push(fahrzeug ? `${fahrzeug} (${zeile.fzg_typ})` : `Art ${zeile.fzg_typ}`);
    teile.push(el("span", { klasse: "angaben", text: " · " + angaben.join(" · ") }));

    const links = el("span", { klasse: "links" }, scanLink(zeile.seite));
    if (gesetzt(zeile.artikel)) links.append(" ", wikiLink(zeile.artikel));
    for (const bild of fotoZuZeile.get(zeile.idx) || []) links.append(" ", link("Foto ↗", bild.seite));
    teile.push(" ", links);
    if (zusatz) teile.push(el("span", { klasse: "zusatz", text: " – " + zusatz }));
    return el("li", { klasse }, ...teile);
  }

  function nachIdx(zeilen) {
    const gesehen = new Set();
    return zeilen.filter(z => !gesehen.has(z.idx) && gesehen.add(z.idx));
  }

  function zeigen(text, fahrzeugart) {
    const ergebnis = document.getElementById("ergebnis");
    const beginn = performance.now();
    let antwort;
    try {
      antwort = Suche.auskunft(eintraege, bezirke, text, fahrzeugart || null);
    } catch (fehler) {
      ergebnis.replaceChildren(el("p", { klasse: "meldung", text: "Kein Kennzeichen erkannt. Beispiel: IA 4980, I? 49*" }));
      return;
    }

    const [bezirk, nummer] = antwort.lesung;
    const kopf = el("p", { klasse: "lesung" }, "Gelesen: ", el("strong", { text: `${bezirk} ${nummer}` }),
      antwort.gebiet ? ` · ${antwort.gebiet}` : /[?*]/.test(bezirk) ? " · Bezirk offen" : null);
    const inhalt = [kopf];

    const treffer = antwort.treffer;
    const halter = new Set(treffer.filter(t => t.artPasst !== false).map(t => t.zeile.halter)).size;
    const widerspricht = treffer.filter(t => t.artPasst === false).length;
    const zaehlung = antwort.urteil === Suche.URTEILE.UNBEKANNTER_BEZIRK || treffer.length === 0 ? "" : " (" + [
      `${zahl(treffer.length)} Treffer`,
      widerspricht ? `davon ${zahl(widerspricht)} ${widerspricht === 1 ? "passt" : "passen"} nicht zur Fahrzeugart` : null,
      halter ? `${zahl(halter)} Halter` : null,
    ].filter(Boolean).join(", ") + ")";
    inhalt.push(el("p", { klasse: "urteil" }, "Urteil: ", el("strong", { text: antwort.urteil }), zaehlung));

    if (antwort.urteil === Suche.URTEILE.UNBEKANNTER_BEZIRK) {
      inhalt.push(el("p", { klasse: "hinweis", text: HINWEIS_BEZIRK }));
    } else if (treffer.length === 0) {
      inhalt.push(el("p", { klasse: "hinweis", text: HINWEIS_LUECKEN }));
    } else {
      inhalt.push(el("p", { klasse: "hinweis", text: HINWEIS_BELEG }));
      if (treffer.length > HOECHSTENS) {
        inhalt.push(el("p", { klasse: "meldung",
          text: `${zahl(treffer.length)} Treffer, gezeigt werden die ersten ${HOECHSTENS}. Bitte genauer eingeben.` }));
      }
      const geordnet = treffer.filter(t => t.artPasst !== false).concat(treffer.filter(t => t.artPasst === false));
      const gezeigt = geordnet.slice(0, HOECHSTENS);
      inhalt.push(el("ul", { klasse: "trefferliste" }, ...gezeigt.map(t =>
        t.artPasst === false ? zeileBeschreiben(t.zeile, "treffer widerspricht", "passt nicht zur Fahrzeugart")
          : zeileBeschreiben(t.zeile, "treffer"))));
      if (gezeigt.some(t => gesetzt(t.zeile.artikel))) {
        inhalt.push(el("p", { klasse: "hinweis" }, HINWEIS_WIKIPEDIA, link("Mehr in Kapitel 9 ↗", KAPITEL_9)));
      }
    }

    const aehnlich = nachIdx(antwort.aehnlich);
    if (aehnlich.length) {
      inhalt.push(el("h3", { text: "Könnte auch sein (ein Zeichen anders)" }));
      if (aehnlich.length > HOECHSTENS_AEHNLICH) {
        inhalt.push(el("p", { klasse: "meldung", text: `${zahl(aehnlich.length)} Einträge, gezeigt werden die ersten ${HOECHSTENS_AEHNLICH}.` }));
      }
      inhalt.push(el("ul", { klasse: "trefferliste" },
        ...aehnlich.slice(0, HOECHSTENS_AEHNLICH).map(z => zeileBeschreiben(z, "aehnlich"))));
    }

    const bilder = Suche.fotosZurSuche(treffer.map(t => t.zeile), fotos);
    if (bilder.length) {
      inhalt.push(el("h3", { text: "Fotos mit dieser Lesung" }));
      inhalt.push(el("ul", { klasse: "fotoliste" }, ...bilder.map(bild => el("li", {},
        link(bild.titel, bild.seite) || bild.titel,
        el("span", { klasse: "angaben", text: ` · ${bild.jahr} · gelesen „${bild.lesung}“ · Sicherheit: ${bild.sicherheit} · ${bild.lizenz}` })))));
    }

    ergebnis.replaceChildren(...inhalt);
    ergebnis.dataset.suchdauer = String(Math.round(performance.now() - beginn));
  }

  function suchen(text, fahrzeugart) {
    const adresse = new URL(window.location.href);
    adresse.searchParams.set("k", text);
    if (fahrzeugart) adresse.searchParams.set("art", fahrzeugart); else adresse.searchParams.delete("art");
    history.replaceState(null, "", adresse);
    zeigen(text, fahrzeugart);
  }

  // ---------- Tabelle ----------

  function seitenFormatter(zelle) {
    return scanLink(zelle.getValue()) || "";
  }

  function tabelleBauen() {
    // itemFormatter: Tabulator setzt die Einträge der Auswahl sonst per innerHTML ein
    const alsText = label => Object.assign(document.createElement("span"), { textContent: label });
    const auswahl = { headerFilter: "list",
      headerFilterParams: { valuesLookup: true, clearable: true, sort: "asc", itemFormatter: alsText } };
    const text = { headerFilter: "input", headerFilterPlaceholder: "filtern …" };
    for (const zeile of eintraege) {
      zeile._suchtext = [zeile.kennzeichen, zeile.familienname, zeile.vorname, zeile.titel, zeile.beruf, zeile.berufsgruppe,
        zeile.firma, zeile.wohnort, zeile.adresse, zeile.gemeinde_heute, zeile.staat_1909].join(" ").toLowerCase();
    }
    tabelle = new Tabulator("#tabelle", {
      data: eintraege,
      index: "idx",
      height: "70vh",
      layout: "fitDataStretch",
      placeholder: "Keine Einträge",
      columns: [
        { title: "Kennzeichen", field: "kennzeichen", frozen: true, ...text },
        { title: "Familienname", field: "familienname", ...text },
        { title: "Vorname", field: "vorname", ...text },
        { title: "Titel", field: "titel", ...text },
        { title: "Beruf", field: "beruf", maxWidth: 260, ...text },
        { title: "Berufsgruppe", field: "berufsgruppe", ...text },
        { title: "Firma", field: "firma", maxWidth: 260, ...text },
        { title: "Wohnort", field: "wohnort", ...text },
        { title: "Adresse", field: "adresse", maxWidth: 260, ...text },
        { title: "Gemeinde heute", field: "gemeinde_heute", ...text },
        { title: "Staat 1909", field: "staat_1909", ...auswahl },
        { title: "Haltertyp", field: "haltertyp", ...auswahl },
        { title: "Art", field: "fzg_typ", ...auswahl },
        { title: "Seite", field: "seite", sorter: "number", formatter: seitenFormatter, headerFilter: "number",
          headerFilterPlaceholder: "Seite", headerFilterFunc: "=", download: true },
      ],
    });
    const anzeige = document.getElementById("anzahl-zeilen");
    const zaehlen = zeilen => { anzeige.textContent = `${zahl(zeilen)} von ${zahl(eintraege.length)} Einträgen`; };
    tabelle.on("tableBuilt", () => zaehlen(eintraege.length));
    tabelle.on("dataFiltered", (filter, zeilen) => zaehlen(zeilen.length));

    let warten = null;
    document.getElementById("freitext").addEventListener("input", ereignis => {
      clearTimeout(warten);
      warten = setTimeout(() => {
        const wort = ereignis.target.value.trim().toLowerCase();
        if (wort) tabelle.setFilter(zeile => zeile._suchtext.includes(wort));
        else tabelle.clearFilter();
      }, 200);
    });
    document.getElementById("csv").addEventListener("click", () =>
      tabelle.download("csv", "automobile1909.csv", { bom: true }, "active"));
  }

  // ---------- Start ----------

  async function laden(name) {
    const antwort = await fetch(`daten/${name}`);
    if (!antwort.ok) throw new Error(`${name}: HTTP ${antwort.status}`);
    return antwort.json();
  }

  async function start() {
    const ergebnis = document.getElementById("ergebnis");
    try {
      const [json, b, f] = await Promise.all([laden("eintraege.json"), laden("bezirke.json"), laden("fotos.json")]);
      eintraege = Suche.zeilenAusJson(json);
      bezirke = b;
      fotos = f;
    } catch (fehler) {
      ergebnis.replaceChildren(el("p", { klasse: "meldung", text: `Die Daten konnten nicht geladen werden (${fehler.message}).` }));
      return;
    }
    for (const bild of fotos) {
      for (const idx of bild.idx) fotoZuZeile.set(idx, (fotoZuZeile.get(idx) || []).concat([bild]));
    }

    const formular = document.getElementById("suchformular");
    const eingabe = document.getElementById("eingabe");
    const fahrzeugart = document.getElementById("fahrzeugart");
    for (const feld of formular.elements) feld.disabled = false;
    formular.addEventListener("submit", ereignis => {
      ereignis.preventDefault();
      suchen(eingabe.value, fahrzeugart.value);
    });

    const parameter = new URLSearchParams(window.location.search);
    if (parameter.has("art") && [...fahrzeugart.options].some(o => o.value === parameter.get("art"))) {
      fahrzeugart.value = parameter.get("art");
    }
    if (parameter.has("k")) {
      eingabe.value = parameter.get("k");
      zeigen(eingabe.value, fahrzeugart.value);
    } else {
      ergebnis.replaceChildren();
    }
    tabelleBauen();
  }

  start();
})();

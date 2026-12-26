// Kennzeichensuche der öffentlichen Seite.
//
// Die Logik folgt src/foto.py Funktion für Funktion (lesen, _muster, _finden, art, art_passt, varianten, auskunft).
// tests/suche.test.mjs bindet beide aneinander: Jeder Prüffall, den src/seite.py mit Python berechnet, muss hier dasselbe
// Ergebnis liefern. Wer hier etwas ändert, ändert es auch in src/foto.py und lässt die Pipeline (Schritt 11) neu laufen.
// Kein DOM in dieser Datei: Sie läuft im Browser (window.Suche) und in Node (module.exports).

(function (global) {
  "use strict";

  const TRENNER = /[\s\-.:/]+/g;
  const NUMMER = /(KRONE ?I+|[0-9?*]+[A-Z]?)$/;
  const AUF_DEM_SCHILD = { "1": "I", "|": "I", "0": "O" };

  // Annahme, keine Messung: Ziffern, die sich auf einem unscharfen Foto ähneln
  const PAARE = ["38", "35", "56", "68", "06", "08", "09", "89", "17"];
  const AEHNLICH = {};
  for (const ziffer of "0123456789") {
    const andere = new Set(PAARE.filter(p => p.includes(ziffer)).map(([a, b]) => (b === ziffer ? a : b)));
    AEHNLICH[ziffer] = [...andere].sort();
  }

  const URTEILE = {
    UNBEKANNTER_BEZIRK: "unbekannter Bezirk",
    KEIN_TREFFER: "kein Treffer",
    EIN_HALTER: "ein Halter",
    MEHRERE_HALTER: "mehrere Halter",
  };
  const ARTEN = { "KrR.": "Kraftrad", "LW.": "Lastwagen" };
  const WAGEN = new Set(["Lxw.", "GW.", "BW.", "KrW.", "PW.", "TW.", "DW."]);

  const hat = (objekt, schluessel) => Object.prototype.hasOwnProperty.call(objekt, schluessel);

  /** Zerlegt eine Lesung in Bezirk und Nummer: 'I A 4980', 'ia-4980' und '1A4980' ergeben alle ['IA', '4980']. */
  function lesen(text) {
    const gross = String(text).toUpperCase().replace(TRENNER, " ").trim();
    const treffer = NUMMER.exec(gross);
    if (!treffer || treffer.index === 0) throw new Error(`Kein Kennzeichen: ${JSON.stringify(String(text))}`);
    const bezirk = gross.slice(0, treffer.index).replace(/ /g, "").replace(/[10|]/g, z => AUF_DEM_SCHILD[z]);
    return [bezirk, treffer[0].replace(/ /g, "")];
  }

  /** Voll verankertes Muster: ? steht für ein Zeichen, * für beliebig viele, alles andere gilt wörtlich. */
  function muster(lesung) {
    const teile = { "?": "[0-9A-Z]", "*": "[0-9A-Z]*" };
    const koerper = [...lesung.join("")]
      .map(z => teile[z] || z.replace(/[.*+?^${}()|[\]\\\/-]/g, "\\$&"))
      .join("");
    return new RegExp(`^${koerper}$`);
  }

  function finden(eintraege, lesung) {
    const m = muster(lesung);
    return eintraege.filter(z => z.nummer !== "-" && m.test(z.schluessel));
  }

  /** Was man auf einem Foto sehen kann: Kraftrad, Lastwagen oder Wagen. null, wenn das Buch es nicht sagt. */
  function art(typ) {
    if (hat(ARTEN, typ)) return ARTEN[typ];
    return WAGEN.has(typ) ? "Wagen" : null;
  }

  /** true oder false, wenn sich Buch und Foto vergleichen lassen, sonst null. Nur das Kraftrad ist eindeutig. */
  function artPasst(typ, gesehen) {
    const imBuch = art(typ);
    if (imBuch === null || gesehen == null) return null;
    if (imBuch === "Kraftrad" || gesehen === "Kraftrad") return imBuch === gesehen;
    return imBuch === gesehen ? true : null;
  }

  /** Die Lesungen, die sich um ein verwechselbares Zeichen unterscheiden: eine Ziffer oder ein I mehr oder weniger. */
  function varianten(lesung, bezirke, ziffern = AEHNLICH) {
    const [bezirk, nummer] = lesung;
    if (!/^[0-9]+$/.test(nummer)) return [];
    const werte = [];
    [...nummer].forEach((ziffer, i) => {
      for (const neu of ziffern[ziffer]) {
        const n = nummer.slice(0, i) + neu + nummer.slice(i + 1);
        if (!n.startsWith("0")) werte.push([bezirk, n]);
      }
    });
    const andere = new Set();
    [...bezirk].forEach((zeichen, i) => { if (zeichen === "I") andere.add(bezirk.slice(0, i) + bezirk.slice(i + 1)); });
    for (let i = 0; i <= bezirk.length; i++) andere.add(bezirk.slice(0, i) + "I" + bezirk.slice(i));
    return werte.concat([...andere].sort().filter(b => hat(bezirke, b)).map(b => [b, nummer]));
  }

  /**
   * Sucht eine Lesung und ordnet das Ergebnis ein, wie foto.auskunft.
   * Treffer, denen die Fahrzeugart widerspricht, bleiben in der Liste (artPasst === false), zählen aber nicht fürs Urteil.
   */
  function auskunft(eintraege, bezirke, text, fahrzeugart = null) {
    const lesung = lesen(text);
    const [bezirk, nummer] = lesung;
    const offen = /[?*]/.test(bezirk) || "?*".includes(nummer[0]);
    if (!offen && !hat(bezirke, bezirk)) {
      return { lesung, gebiet: null, urteil: URTEILE.UNBEKANNTER_BEZIRK, treffer: [], aehnlich: [] };
    }
    const treffer = finden(eintraege, lesung).map(zeile => ({ zeile, artPasst: artPasst(zeile.fzg_typ, fahrzeugart) }));
    const halter = new Set(treffer.filter(t => t.artPasst !== false).map(t => t.zeile.halter)).size;
    const urteil = halter === 0 ? URTEILE.KEIN_TREFFER : halter === 1 ? URTEILE.EIN_HALTER : URTEILE.MEHRERE_HALTER;
    const aehnlich = varianten(lesung, bezirke).flatMap(v => finden(eintraege, v));
    return { lesung, gebiet: offen ? null : bezirke[bezirk], urteil, treffer, aehnlich };
  }

  /** Die Fotos, deren Lesung auf mindestens einen der Treffer passt. */
  function fotosZurSuche(treffer, fotos) {
    return fotos.filter(bild => {
      const m = muster(lesen(bild.lesung));
      return treffer.some(zeile => m.test(zeile.schluessel));
    });
  }

  /** Wandelt {spalten, zeilen} aus eintraege.json in eine Liste von Objekten. */
  function zeilenAusJson(json) {
    return json.zeilen.map(werte => Object.fromEntries(json.spalten.map((spalte, i) => [spalte, werte[i]])));
  }

  const Suche = { lesen, muster, art, artPasst, varianten, auskunft, fotosZurSuche, zeilenAusJson, URTEILE, AEHNLICH, ARTEN, WAGEN };
  if (typeof module !== "undefined" && module.exports) module.exports = Suche;
  else global.Suche = Suche;
})(typeof window !== "undefined" ? window : globalThis);

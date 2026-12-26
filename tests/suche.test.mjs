// Bindet docs/suche.js an src/foto.py: Jeder Prüffall aus docs/daten/pruefe_suche.json (geschrieben von src/seite.py)
// muss in JavaScript dasselbe Ergebnis liefern wie in Python.
import { test } from "node:test";
import assert from "node:assert";
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";

const require = createRequire(import.meta.url);
const Suche = require("../docs/suche.js");
const laden = name => JSON.parse(readFileSync(new URL(`../docs/daten/${name}`, import.meta.url), "utf-8"));

const eintraege = Suche.zeilenAusJson(laden("eintraege.json"));
const bezirke = laden("bezirke.json");
const fotos = laden("fotos.json");
const pruefaelle = laden("pruefe_suche.json");
const ids = zeilen => [...new Set(zeilen.map(z => z.idx))].sort((a, b) => a - b);

test("Prüffälle vorhanden", () => assert.ok(pruefaelle.length >= 230));

test("breite Suche bleibt schnell", () => {
  const beginn = performance.now();
  const a = Suche.auskunft(eintraege, bezirke, "I? *", null);
  const dauer = performance.now() - beginn;
  assert.ok(a.treffer.length > 30000, `${a.treffer.length} Treffer`);
  assert.ok(dauer < 500, `${Math.round(dauer)} ms`);
});

for (const fall of pruefaelle) {
  test(`${JSON.stringify(fall.eingabe)} / ${fall.fahrzeugart}`, () => {
    if (fall.fehler) return assert.throws(() => Suche.lesen(fall.eingabe), /Kein Kennzeichen/);
    const a = Suche.auskunft(eintraege, bezirke, fall.eingabe, fall.fahrzeugart);
    assert.deepStrictEqual(a.lesung, fall.lesung);
    assert.strictEqual(a.gebiet, fall.gebiet);
    assert.strictEqual(a.urteil, fall.urteil);
    assert.deepStrictEqual(ids(a.treffer.map(t => t.zeile)), fall.treffer);
    assert.deepStrictEqual(ids(a.treffer.filter(t => t.artPasst === false).map(t => t.zeile)), fall.widerspricht);
    assert.deepStrictEqual(ids(a.aehnlich), fall.aehnlich);
    assert.deepStrictEqual(Suche.fotosZurSuche(a.treffer.map(t => t.zeile), fotos).map(f => f.titel).sort(), fall.fotos);
  });
}

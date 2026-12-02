import json
S="/tmp/claude-0/-home-user-krakow-building-history/ab9c0e4b-661b-5eff-b788-ffaf18f39a01/scratchpad/residents"
special={44:16,315:281,361:323,364:326,367:329,368:330,385:347,387:349,392:354}
def page(s): return special.get(s, s-32)
WL="właściciel realności (Spis właścicieli realności)"
D={
("Floriańska","19"):([
 ("Arcybractwo Miłosierdzia i Banku Pobożnego","właściciel realności (Spis właścicieli realności; druk: „Arcyb. Miłosierdzia i Banku Pobożnego”)",361),
 ("L. Filipkiewicz i Syn","reklama: magazyn sukien męzkich („naprzeciw Hotelu pod Różą”)",105),
 ("Hajto Władysław","wł. restauracyi",130),
 ("Jaśkiewicz Karolina","wł. realn.",145),
 ("Jaśkiewicz Jan","dentysta-technik",145),
 ("Cesarczyk Ludwik","urzędn. kolej.",75),
 ("Sztorc Ludwik","koncepista kolei",281),
 ("Zgodziński Bolesław","przykr. kraw.",315)],
 "Pominięto: brak. Uwaga: spis właścicieli podaje Arcybractwo, a część alfabetyczna Karolinę Jaśkiewicz jako „wł. realn.”."),
("Floriańska","30"):([
 ("Lebenstein Zofia","wdowa po dyr. banku",182)],
 "Właściciel w spisie (nr 30, lc. 335): nazwisko „…dzierscy Stanisław i Stanisława” — pierwsza litera nieczytelna na skanie, pominięto."),
("Floriańska","42"):([
 ("Niedospiał Stanisław","właściciel realności (Spis właścicieli realności; „Hotel polski”)",361)],
 "Nazwisko czytane ze skanu jako „Niedospiał”; kreska nad s niewidoczna w druku/skanie — nie dodano. W części alfabetycznej nie znaleziono wpisów z tym adresem (OCR)."),
("Floriańska","45"):([
 ("Witoszyńska Albertyna","wł. realn. (też w Spisie właścicieli realności)",303),
 ("Michalik Jan","wł. fabr. czek. i cuk.",203),
 ("Sikorowicz Jan","odlewacz żelaza",261),
 ("Kłaput Józef","kelner",159),
 ("Mrozik Antoni","kelner",210),
 ("Kostilek Wilhelm","zawód nieczytelny na skanie",165)],
 "Odrzucono: Płoszaj K?zimierz, kelner (s. 200, skan 232) — jedna litera imienia nieczytelna."),
("Floriańska","1"):([
 ("Sielecki Tadeusz","właściciel realności (Spis właścicieli realności; kamienica „pod Murzynami”)",361),
 ("Barke Zofia","prywatna",44),
 ("Ciepiela Jakób","posługacz poczt.",79),
 ("Korniłowicz Stanisław","słuch. filozofii",164),
 ("Korniłowicz Tadeusz","słuch. medycyny",164)],
 "Odrzucono: „— Wacław, m. szklarski” (skan 229) — na obrazie Floryańska 11, nie 1; Fugel Stanisław (skan 110) — Floryańska 1b."),
("Floriańska","14"):([
 ("Starzewska Franc.","właściciel realności (Spis właścicieli realności; hotel „pod Różą”; imię skrócone w druku)",361),
 ("Mayzel dr Kazimierz","komisarz skarbu",200),
 ("Malewski Zygmunt","urz. muzeum techn.",195),
 ("Sulistrzowski Zygmunt","handlowiec",276),
 ("Bukowska Elżbieta","pryw.",72),
 ("Chrzanowski Wincenty","sł. med.",78),
 ("Kęsek Stanisław","sł. med.",155),
 ("Kosibowicz Tadeusz","słuch. medyc.",165)],
 "Odrzucono: Jero?im Jakób, oficyał sąd. (skan 146) — kolejność liter n/m nieczytelna."),
("Rynek Główny","6"):([
 ("Szarski dr Henryk","I. wiceprez. miasta, star. kongregacyi kupieckiej, wł. realn. (w Spisie właścicieli: „Szara kamienica”)",279),
 ("Lehrfreund dr Zygmunt","adwokat — kancelarya (mieszka św. Sebastyana 7)",182),
 ("Kaczmarczyk Andrzej","pom. handl.",149),
 ("Staszewski Michał","pom. handl.",271),
 ("Olszanowska Zofia","sł. uniw.",220)],
 "Odrzucono: Szarski A?am, akademik (skan 278) — litera imienia nieczytelna."),
("Rynek Główny","8"):([
 ("Porębski August","właściciel realności (Spis właścicieli realności)",385),
 ("Ebertowska Cecylia","warsztat stolarski",97),
 ("Golonka Władysław","tapicer",120),
 ("Rongier Paweł","prof. języka franc.",245)],
 ""),
("Rynek Główny","12"):([
 ("Epstein Juliusz","bankier, wł. r., radca m. (w Spisie właścicieli: Epstein Juliusz, Dr. Stanisław i Sternbachowa Leontyna z Epsteinów)",100),
 ("Epstein Jakób","agronom",100),
 ("Franczak Ludwik","wł. kawiarni",107),
 ("Jarski Józef","krawiec",144),
 ("Ripp Amalia","kupcowa",244),
 ("Silberling Józef","pokostnik",262),
 ("Taschner Maurycy","kupiec",285)],
 "Odrzucono: Wasserreich ?eodor, krawiec damski (skan 295) — pierwsza litera imienia nieczytelna (T/F). Wpisy „Podgórze Rynek gł. 12” (skany 69, 95) dotyczą Podgórza."),
("Rynek Główny","17"):([
 ("Komornicki Wojciech Władysław","właściciel realności (Spis właścicieli realności; współwł. Gostkowska Róża Marya i Podlewska Józefa Marya Placyda)",385),
 ("Munnich Józef","współwł. księg. (mieszka Długa 62)",211),
 ("Lepszy Edward","art. malarz",183),
 ("Dziadur Jakób","pom. woź. poczt.",96),
 ("Gawlisowska Florentyna","krawcowa",113),
 ("Gawłowski Karol","woźny banku",113),
 ("Korzeniowski Antoni","akademik",164),
 ("Niewola Jan","słuch. medyc.",215)],
 "Odrzucono (obraz pokazuje Rynek gł. 37, nie 17 — błąd OCR): Danielak dr Michał (skan 86), Dyrcz Michał (skan 96). Nie sprawdzono nazwiska nagłówkowego dla „— Klemens, fryzyer” (skan 89), „— Ludwik, mechanik” (skan 123), „— Rudolf, czel. zegarm.” (skan 317) — pominięto. Nazwisko „Munnich” podano jak na skanie (bez widocznego umlautu)."),
("Rynek Główny","47"):([
 ("Fritsch Herman, Julia i Artur","właściciele realności (Spis właścicieli realności; „Hotel drezdeński”)",385),
 ("Jankowski Ludwik","zarz. hotelu Drezdeń",143)],
 ""),
("Sławkowska","6"):([
 ("Lenert Franciszek","kupiec, wł. realn. (w Spisie właścicieli: Lenert Franc. i Feliksa, „pod garnkiem”)",183),
 ("Królik Andrzej","rymarz i siodlarz",171),
 ("Gwizd Jan","czel. krawiecki",129),
 ("Madeja Michał","szewc",193),
 ("Niedźwiecka Marya","nauczycielka",214),
 ("Niedźwiecka Zofia","urz. Tow. Wzaj. Ub.",214)],
 "Pozostałe trafienia OCR (skany 56, 113, 142, 187, 208, 226, 266) nie sprawdzone na obrazie — pominięto (limit czasu)."),
("Sławkowska","10"):([
 ("Starzewski dr Tadeusz i Helena","właściciele realności (Spis właścicieli realności)",387),
 ("Smolarski dr Kazimierz","adwokat",265)],
 "Skany 63 i 301 to reklamy z adresem Sławkowska 10 — nie sprawdzone."),
("Sławkowska","32"):([
 ("Epstein Marya","wł. realn. (też w Spisie właścicieli realności)",100),
 ("Andre Klementyna","pryw.",45),
 ("Staniszewski Jakób","substytut kolej.",270)],
 ""),
("Świętego Jana","12"):([
 ("Bąkowski dr Klemens","właściciel realności (Spis właścicieli realności)",367),
 ("Skąpski dr Józef","adwokat",263)],
 ""),
("Świętego Jana","14"):([
 ("Towarzystwo Zaliczkowe Urzędników w Krakowie","właściciel realności (Spis właścicieli realności)",367),
 ("Szaszewski Władysław","pom. techniczny",279),
 ("Florkiewicz Leon","monter elektr. m.",107),
 ("Nalborczyk Maksymilian","blacharz",212),
 ("Roman Antoni","czel. stolarski",245),
 ("Solawa Jan","czel. fortep.",266),
 ("Zakulski Stanisław","m. ciesielski",312)],
 "Odrzucono: Chary?ek Józef, woźny sądowy (skan 76) i Pa?czyński Mikołaj, emeryt (skan 224) — litera nazwiska nieczytelna. Głowiński Franciszek (skan 118) nie sprawdzony."),
("Grodzka","13"):([
 ("Schwarz Leon","kupiec, wł. realn. (też w Spisie właścicieli realności)",258),
 ("Weiner dr Filip","adw.",297),
 ("Laszczyk Józef","czel. blacharski",191),
 ("Smośno Stanisław","listonosz",265)],
 ""),
("Grodzka","1"):([
 ("Sulikowski Aleksander (spadkobiercy) i Helena","właściciele realności (Spis właścicieli realności: „Sulikowskiego Aleksandra spadkobiercy i Helena”)",364),
 ("Gajewska Aniela","prac. sukien damskich",111)],
 "Odrzucono: „Grodzka 11” (skany 231, 300). Trafienia „Grodzka 1. 51.” (skany 48, 102, 206) i skan 180 nie sprawdzone."),
("Szeroka","34"):([
 ("Silberberg Izydor Abraham","właściciel realności (Spis właścicieli realności, z współwł.: Maks Löbl, Arian Ernestyna, Englander Anna, Gross Adela, Brus Regina, Silberberg Szymon)",392),
 ("Heuberger Wilhelm","czel. malarski",134),
 ("Piorecki Andrzej","czel. ciesielski",231),
 ("Silberstein Efroim","pom. handl.",262),
 ("Silberstein Selig","lakiernik",262)],
 "Nie sprawdzono na obrazie: „— Siniche, tandeciarz” (skan 254)."),
("Józefa","40"):([
 ("Piller Abraham","właściciel realności (Spis właścicieli realności)",368),
 ("Freundlich Abraham","tragarz",108),
 ("Staubsinger Leib","handlarz",271),
 ("Buchsbaum Sara","wdowa",71)],
 ""),
}
targets=json.load(open(f"{S}/targets.json"))
out=[]; n=0
for t in targets:
    ents,notes=D[(t["street"],t["number"])]
    es=[{"name":a,"occupation":b,"scan":s,"page":page(s)} for a,b,s in ents]
    scans=sorted({e["scan"] for e in es})
    src=[{"title":f"Księga adresowa Królewskiego Stołecznego Miasta Krakowa i Podgórza 1913, s. {page(s)} (skan {s})","url":f"https://www.mtg-malopolska.org.pl/images/skany/ksiegaadresowa1913djvu/ksiegaadresowa1913.pdf#page={s}"} for s in scans]
    n+=len(es)
    out.append({"street":t["street"],"number":t["number"],"entries":es,"sources":src,"checked_on_image":True,"notes":notes})
json.dump(out,open(f"{S}/residents_1913.json","w"),ensure_ascii=False,indent=1)
print(len(out),n)

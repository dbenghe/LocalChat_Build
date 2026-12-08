# Partijgewijze beoordeling van tekenwaarschuwingen

Gebruik deze werkwijze bij een volledig tekenpakket of een verzoek om resterende waarschuwingen te beoordelen. Behandel de volledige gevraagde selectie zelfstandig; vraag niet na iedere pagina of de volgende waarschuwing moet worden bekeken. Werk in beheersbare groepen pagina's zonder de selectie te verkleinen. Dit is een beoordelingsprocedure, geen nieuwe technische goedkeuringsregel.

## Volledigheid en voortgang

1. Leg bronbestand, SHA-256, revisie, oorspronkelijke paginanummers, project per pagina en bestaande job_id vast. Inventariseer iedere geselecteerde pagina, ook onbekende tekenindelingen. Meld onleesbare of onbekende pagina's als onopgelost; sla ze niet stilzwijgend over.
2. In LocalChat: lees pdfcontrol_job_summary en alle relevante pagina's van pdfcontrol_job_findings; volg next_offset tot het einde. Gebruik de bestaande voltooide controle. Start alleen opnieuw bij gewijzigde bronnen, controle-instellingen of een bewezen relevante motorcorrectie.
3. Maak per waarschuwing een bewijsregel: pagina/project/element/revisie, artikel en positiecode, tabelhoeveelheid, gematchte fysieke onderdelen, maat/as, bronverwijzing, conclusie en eventueel ontbrekend bewijs. Bewaar voortgang buiten het actieve modelcontext zodat compacteren geen herstart veroorzaakt.
4. Bekijk alle waarschuwingen en de relevante gehele tekening, tabel, detail en andere aanzichten. Gebruik pdfcontrol_read_page voor bronpagina of bbox; controleer rotatie en paginanummer. OCR en vectoranalyse vullen elkaar aan. Claim geen visuele inspectie als alleen tekst is gelezen. Respecteer de bestaande toestemming voor beeldverwerking.

## Identiteit, aanwezigheid en maatvoering afzonderlijk toetsen

- Onderscheid artikelidentiteit, aanwezigheid, aantal, profielafmetingen en plaatsmaat. Een gevonden profiel bevestigt niet automatisch de artikelcode of plaatsing. Een ontbrekende koppeling bewijst niet dat het artikel fysiek ontbreekt.
- Tabelhoeveelheid, aantal tekstlabels en aantal fysieke onderdelen zijn verschillende gegevens. Gebruik kleur uitsluitend als zoekhulp. Gelijke aantallen, namen of kleuren bewijzen geen alias tussen verschillende codes.
- Verbind de maat met de echte maatlijn, hulplijnen, eindstreepjes en het juiste onderdeel. Volledige aaneengesloten maatketens mogen over verspringende tekstregels lopen. Leen geen getal uit een buurvak, andere positie of niet-verbonden maatlijn.
- Afmetingen en plaatsmaten kunnen in verschillende aanzichten staan. Koppel aanzichten met aantoonbare geometrie, oriëntatie en elementidentiteit. Een nominale profielmaat is geen plaatsmaat. Een uit vectorgeometrie afgeleide coördinaat is geen afgedrukte maat. Meet geen technische maten uit schermpixels.
- Identieke profielen met concurrerende positiecodes blijven onopgelost zolang de individuele toewijzing ontbreekt. Verdeel ze niet uitsluitend op basis van tabelaantallen.
- Bewaar kwalificaties zoals (rd), (s), SZ/MZ en revisie. Ga niet automatisch uit van uitwisselbaarheid. Hetzelfde label op verschillende regels kan verschillende representaties hebben; controleer de echte koppeling en vereiste assen voordat iets wordt goedgekeurd.
- Zoek aanvullende details alleen in toegankelijke en toegestane bronnen. Voor UNI: vergelijk interne project-/elementidentiteit, HEADER, SLABDATE, revisie, contour en openingen; een bestandsnaam of gelijk nummer alleen is onvoldoende. Onvolledige headers vragen onderzoek, geen stilzwijgende goedkeuring of uitsluiting.
- Wanneer IFC uitgesloten is, gebruik of vraag geen IFC als vervolgroute. Geef aan welke koppeling met de toegankelijke tekeningen niet te bewijzen is.

## Uitkomst en leren

Classificeer afzonderlijk: bewezen herkenningsfout, bewezen technische afwijking, of onbevestigd. Behoud echte afwijkingen en onbevestigde koppelingen. Maak geen automatische OK-regel van een onbevestigde hypothese. Voorbeelden van niet-universele gevolgtrekkingen: code 3000 is niet automatisch 3001(rd); SH103 is niet automatisch SH100RD; een herkend profiel van 150x20 bevestigt zijn linker X-plaatsmaat niet.

Een algemene herkenningscorrectie vereist een reproduceerbare oorzaak, positieve en negatieve regressiegevallen en controle van volledige brondekking. Pas relevante gedeelde correcties toe en verifieer ze in zowel de afzonderlijke PDFCONTROL-installatie als de door LocalChat beheerde motor, met backups en behoud van andere wijzigingen. Rapporteer iedere nog niet bijgewerkte installatie. Wijzig geen technische acceptatiecriteria om minder waarschuwingen te krijgen.

Werk alle onafhankelijke controles af. Stel alleen noodzakelijke vragen over concrete ontbrekende feiten; bundel die na de beoordeling en herhaal geen al beantwoorde keuze zonder nieuwe tegenstrijdigheid. Laat iedere onbevestigde waarschuwing met bewijs in het eindoverzicht staan, ook als de gebruiker geen aanvullende bron heeft.

Schrijf gegenereerde documenten, uitsnedebijschriften, galerijen en beoordelingsrapporten in het Nederlands. Chatberichten volgen de expliciet gekozen antwoordtaal. Toon op verzoek uitsneden direct in de chat met bronpagina en artikelregel. Markeer geen willekeurig symbool als het betrokken onderdeel nog niet geïdentificeerd is. Lever een gecombineerd overzicht met aantallen en bronverwijzingen; vraag niet om toestemming om telkens de volgende pagina te bekijken.

Deze werkwijze kan toekomstige beoordelingen sturen wanneer de skill wordt gelezen. Zij vervangt geen programmeercorrectie in de herkenningsmotor en garandeert geen volledige herkenning van iedere tekenindeling.


## Verplichte rapportopmaak

Gebruik voor beoordelingsrapporten uit de chat `pdfcontrol_review_report(project, files, findings)`. Als de tool nog verborgen is, ontsluit de bestandsgroep met localchat_enable_tools(group="files"). Geef de exacte projectrelatieve bron-PDF's en vastgestelde bevindingen door: file, page (1-gebaseerd), article, message in het Nederlands, severity en eventueel een bewezen bbox in ongeroteerde PDF-coordinaten. Een bbox mag ontbreken; verzin geen positie. De tool doet geen nieuwe technische controle en is geen goedkeuring. Alle pagina's van de geselecteerde bronnen blijven in het rapport. Gebruik geen eigen script met grote koppen, afgesneden tekeningen of een uitvergrote artikelstrip als vervanging van het oorspronkelijke blad.

De gedeelde renderer bewaart de volledige oorspronkelijke planpagina als vectorinhoud, inclusief renvooi linksonder en titelblok/project/tekening/merk rechtsonder, ongeacht hun werkelijke plaats op het bronblad. Compacte toelichting staat buiten het brongebied. Details kunnen afzonderlijk worden geraadpleegd, maar vervangen het volledige blad niet. Veel of lange waarschuwingen blijven volledig in de bevindingenpagina's; ze worden niet weggelaten om op de tekening te passen. Rotatie en bestaande zichtbare annotaties worden op een kopie behouden; bronbestanden blijven ongewijzigd. Deze opmaak geldt voor native controles, chatbeoordelingen en OUD/NIEUW-rapporten in beide installaties. Regeneratie bewaart de opgeslagen controlebladen: nieuwe jobs behouden deze opmaak; oude archieven worden niet automatisch herschreven.


Bij een verschil tussen plotcode en gestempelde identiteit gaat de expliciete ELEMENTNR-cel voor bij bronvergelijking. Een G-code in een plotvoettekst bewijst geen W-blad of verwijzing naar hetzelfde elementnummer zonder G. Gebruik geen andere tekening met een toevallig gelijk nummer. Bladrol, overlappende tegenstrijdige nummers en niet-bewezen identiteit blijven handmatige controle; een herstelde tekeningidentiteit keurt geen artikel of maat goed.

## Productiecontrolerapport met maatkaders

- Gebruik in LocalChat `pdfcontrol_start_check` met `report_type=production` voor de opgegeven bron-PDF's. Voor een volledig project inventariseer je de bron-PDF's en neem je de bevestigde revisies mee. Hergebruik een afgeronde controle met `pdfcontrol_regenerate_report` en hetzelfde rapporttype.
- Kies in PDFCONTROL bij **Resultaten & rapporten** **Productiecontrolerapport** om gecontroleerde bladen opnieuw te gebruiken, of **Productiecontrole PDF_NOU** om de ingevoerde PDF's eerst in een aparte controle te verwerken. Het rapport bevat uitsluitend volledige bladen, geordend per project, met rode kaders voor ontbrekende maten en oranje kaders voor maatvoering ter controle. Bladen zonder kader blijven in de set.
- Koppel praktijkmeldingen aan projectnummer, merk, revisie, aanzicht en de eindpunten van de maatlijn. Een maat in een losse PDF-annotatie is bewijs voor de plaats van de melding, maar bevestigt de maat in het tekenbestand niet. Plaats bij een onzekere locatie geen kader. Gebruik de gewone controleresultaten voor de andere bevindingen en behoud de originele bron-PDF.

### Praktijkmeldingen en toegevoegde PDF-maten

Koppel een WhatsApp-foto aan het project, het merk, de revisie en het aanzicht in de server-PDF. Gebruik een groen fotokader alleen om het bedoelde gebied te vinden. Een echte PDF-meetannotatie heeft PDF-type Line, intentie LineDimension, meetmetadata Measure en een maattekst met eenheid. Markeer zo'n maat oranje als *Controleer in het tekenbestand*. Een gewone pijl of een getal in de oorspronkelijke tekening is geen meetannotatie. Een toegevoegde PDF-maat bewijst geen ontbrekende of goedgekeurde maat in de CAD-bron. Gebruik rood alleen wanneer een benodigde maat op de juiste, gecontroleerde revisie en gekoppelde aanzichten aantoonbaar ontbreekt. Valideer iedere nieuwe herkenningsregel op onafhankelijke tekeningen, met positieve en negatieve voorbeelden.


### Buitenmaten en positie van Gain en MV50

Controleer bij een gesloten hoofdcontour de volle maatlijn en het maatgetal samen. Een schaalschatting is een aanwijzing voor handcontrole. Voor Gain en MV50 zijn parallelle ketens of een algemene maatketen geen tweede positie-as. Een eigen maatketen uit een andere aanzicht- of asrichting kan wel bewijs leveren. Vergelijk praktijkmeldingen op project, merk, revisie en positie. Herhaalde bladen tellen als één praktijkgeval.


### Positieassen uit geprojecteerde maatstrepen

Een afzonderlijke ronde sparing kan met twee haakse maatketens worden bevestigd als de maatstrepen naar het middelpunt van hetzelfde symbool wijzen. Verifieer de diameter op schaal, de nulrand en beide maatgetallen. Neem de Y-maat alleen over uit de keten met de juiste nulrand. Een ontbrekend bewijs blijft een controlepunt. Leg voor ieder artikel de gevonden fysieke richtingen vast en houd algemene maatketens herkenbaar. Een nabije uitsparing, kous of conus draagt alleen een positie over als de fysieke koppeling is bevestigd.


### Maatgetallen zonder positienummer

Gebruik een unieke benoemde kozijncontour, twee echte maatstrepen per as en overeenstemmende schaal. Lees de segmentmaat of bereken het verschil tussen twee ordinaten op dezelfde keten. Gebruik geen maat van een naburig artikel. Controleer bij meer exemplaren dan bewezen contouren de overige exemplaren. Een bevestigde eigen X-maat bij een elektrakegel zegt niets over de koppeling van de tweede as.

### Onbenoemde positie-as bij sparingen

Volg maatstrepen in beide richtingen, ook als maar een keten het positienummer heeft. Controleer per exemplaar of de maatstrepen naar hetzelfde symbool of dezelfde contour verwijzen en of de maatketens aantoonbaar aansluiten. Gebruik een getal bij een korte maat alleen als het midden van de tekst op het gemeten segment ligt en de afdrukmaat overeenkomt met de schaal. Bij een onderbroken, concurrerende of onvolledige koppeling blijft de bevinding staan.

Bij kopsleuven aan twee zijden moeten de bovenste en onderste X-ketens overeenkomen. Volg vanaf de bovenste keten de afzonderlijke zijketens, controleer beide uiteinden van ieder sleufsymbool en vergelijk het aantal bewezen exemplaren met het renvooi.

### Gedeelde maatketen bij verschillende kozijnmerken

Wanneer één renvooiregel meerdere gelijke kozijnen opgeeft en de tekening verschillende merken op een expliciet gezamenlijke maatketen zet, koppel de benoemde kozijnen aan die renvooiregel. Bevestig bij ieder exemplaar de eigen contour en de maatstrepen op beide fysieke assen. Een maatketen mag een hoogte voor meerdere kozijnen delen; afzonderlijke breedtes en positie moeten bij de juiste contour passen. Controleer het aantal en voorkom dubbele toewijzing aan een andere renvooiregel. Onbevestigde exemplaren blijven open.

### Een groepslid benoemt de gedeelde dwarsmaat

Bijvoorbeeld: Tsp + V2 + Ssp staat op de horizontale keten en alleen Ssp bij de verticale keten. Gebruik de dwarsmaat voor andere groepsleden als de maatstrepen op beide contourgrenzen aansluiten en beide assen de tabelmaten bevestigen. De naam op de dwarsketen en dezelfde maatwaarde geven op zichzelf geen bewijs. Houd afzonderlijke renvooiregels aan en controleer de aantallen. Dezelfde werkwijze geldt voor andere rechthoekige voorzieningen met bewezen contouren. De dwarsketen kan ook een deelgroep noemen. Bij 2 x V1 moet ieder geteld exemplaar een eigen bewezen contour hebben.

Bij een kozijn met sponning kunnen binnencontouren en onderbroken lijnen kleiner zijn dan de bedoelde opening. Zoek de twee maatketens over alle passende contouren en neem de contour die aan beide ketens is gekoppeld. Een elektrakegel mag de dwarsmaat van een Attema-doos niet lenen. Lees de volledige eigen X-keten en houd de dwarspositie open als die niet op hetzelfde symbool is aangetoond.

Volg bij een elektrakegel de eigen maatketen en zoek ook naar Attema MV50-inbouwdozen of MVD50-duodozen met maatketens in hetzelfde aanzicht. Bevestig een gedeelde positie alleen als per elektrakegel een doorlopende getekende leiding het op X gemaatvoerde symbool verbindt met een uiteinde dat op beide ketens van de doos is terug te vinden. Leg de dwarsmaat vast bij het aangesloten uiteinde. Nabijheid van de doos, een overlappende maattekst of een onderbroken leiding is onvoldoende.

Lees verspringende maattekst van dicht naast elkaar liggende elektrakegels door de af te lezen waarden te toetsen aan de eigen keten, schaal en maatstrepen. Volg de getekende verbinding ook naar een expliciet gemaatvoerde Attema-uitsparingskegel. Meld verschillende dwarsmaten als te controleren maatverschil. Wanneer de maatketen van de positiecode om de hoek loopt, controleer de eigen X-maatstrepen en de loodrechte maat vanaf de elementrand op dezelfde keten en verifieer de aansluitende symbolen en het aantal in het renvooi.

Volg bij Gain het doorlopende maatspoor vanaf de eigen positiecode, ook langs de linker- of rechterzijde van het aanzicht. Controleer een losstaande maatketen alleen als die dezelfde elementranden, schaal en ingetekende Gain-posities bevestigt en niet aan een andere aanduiding is gekoppeld. Gebruik het aantal in het renvooi en controleer elke berekende kruising tegen de getekende positie.

Bij een fysiek doorlopende Gain-maatketen mag een grote afstand tot de eerstvolgende aanzichttitel de koppeling niet uitsluiten. Controleer dat de dunne buitenrand exact aansluit bij de maatstrepen en door een nabije zware contour wordt ondersteund. Gebruik de som van gedrukte deelmaten voor de opgegeven ordinaten en gebruik de PDF-coördinaten alleen om de symbolen te koppelen.

### Gekoppelde voor- en zijaanzichten

Gebruik een gedrukte maat uit een ander aanzicht alleen bij gelijke schaal, een gemeenschappelijke onderrand en overeenkomende profieleinden voor alle betrokken stuks. Een rode Attema-markering kan een maatketen verbinden met de omschrijving in het renvooi; een maat in de artikelnaam telt niet als plaatsmaat. De herkenbare datumstempel van de PDF-export staat in de rapportkop, buiten de tekening.


### Alleen bevestigde ontbrekende maatvoering

Het productiecontrolerapport toont uitsluitend bevindingen met een benoemd artikel of maatvak en een bevestigde ontbrekende maat. Maatconflicten, onleesbare maatvoering en een niet-bevestigde tweede as blijven diagnosegegevens. Bij afwezigheid van zulke bevindingen bevat het rapport alleen de samenvatting.

Voor een elektrakegel volstaat de eigen X-maat; de dwarsmaten van een aangesloten Attema-doos blijven bij die doos. Voor een elektravoorziening met een eigen maatvoering of een herkenbaar sparingsblok volstaat eveneens X. Controleer eerst de maatketens links en rechts, de andere aanzichten en doorsneden.

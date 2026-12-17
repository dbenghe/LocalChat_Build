## 1.33.12 — WeTransfer via openbare browserbediening

`download_url` opent WeTransfer automatisch in een eigen tijdelijk Edge/Chrome-profiel en bedient uitsluitend de zichtbare downloadknoppen. Outlook-safelinks en publieke redirects blijven ondersteund. De download wordt pas geleverd na voltooiing door de browser, groottecontrole, SHA-256-readback en voor ZIP-bestanden een inhoudelijke CRC-controle. Bestaande bronnen worden nooit overschreven door de browserroute; een gelijknamig bestand krijgt een volgnummer. Geen automatische uitvoering of extractie van het pakket.

Lokale projectpaden, alleen-lezen, schrijf-/browsertoestemming en Stop blijven actief. Het bestaande browserprofiel, wachtwoorden en cookies worden niet gelezen. Geen gereconstrueerde transfer-API, CAPTCHA-omzeiling of verzonnen verval-/wachtwoordstatus. Een zichtbaar wachtwoord-, login- of verificatiescherm vereist gebruikersactie. Edge of Chrome moet aanwezig zijn; er zijn geen extra npm/Python-pakketten nodig. Een niet-herkende downloadpagina blijft een eerlijke fout en kan handmatig worden geopend.

# LocalChat — chat cu ChatGPT, Claude sau un API propriu, cu acces la fișiere și PDFCONTROL

Aplicație desktop portabilă (Java). Nu se instalează nimic: folderul `LocalChat` conține și Java
(`runtime\`) și PDFCONTROL cu Python-ul și OCR-ul lui (`pdfcontrol\`). Îl poți copia oriunde,
inclusiv pe un stick (~250 MB).

## Pornire

Dublu-click pe **`Porneste LocalChat.bat`** (în `C:\LocalChat`).

- **Enter** = trimite, **Shift+Enter** = rând nou
- **Stop** oprește imediat (și comenzile pornite); ce s-a făcut până atunci rămâne în conversație
- **Conversație nouă**, iar meniul **Conversații > Istoric** redeschide o conversație veche, ca s-o continui
- **Deschide Downloads** deschide folderul Downloads al utilizatorului de pe PC-ul curent

## Furnizori

| Furnizor | Ce pui în aplicație |
|---|---|
| ChatGPT (OpenAI) | cheie de la https://platform.openai.com/api-keys |
| Claude (Anthropic) | cheie de la https://console.anthropic.com/settings/keys |
| API custom (compatibil OpenAI) | URL-ul serverului + cheia, dacă e nevoie (Ollama `http://localhost:11434/v1`, LM Studio `http://localhost:1234/v1`, OpenRouter `https://openrouter.ai/api/v1`) |

Cheile API au facturare separata. Furnizorul **ChatGPT (cont)** foloseste separat autentificarea oficiala si utilizarea planului ChatGPT pentru cereri eligibile, cu permisiunea contului. Disponibilitatea depinde de cont si se confirma la o cerere reusita.
Cu tool-uri, un singur mesaj poate face multe cereri la model (fiecare pas = o cerere), deci costă mai mult.

## Folder de lucru și tool-uri

Bifează **Tool-uri** și alege **Folderul de lucru** (de ex. `Downloads\PRODUCTIE`). Modelul primește unelte și le
folosește singur, indiferent de furnizor:

| Tool | Ce face |
|---|---|
| `list_dir`, `find_files`, `search_text` | listează foldere, caută fișiere (`*.pdf`, `507*/**/*.eml`), caută text în fișiere |
| `read_file` | citește text, `.eml`, CSV, JSON, **PDF** (stratul de text), **.docx**, **.xlsx** |
| `write_file`, `append_file`, `edit_file`, `make_dir` | creează și modifică fișiere text |
| `copy_path`, `move_path` | copiază sau mută fișiere și foldere (și pe server / unități de rețea) |
| `list_stray_files`, `cleanup_stray_files` | arata si sterg (dupa confirmare) fisierele ajutatoare ramase in folderul proiectului |
| `run_command` | rulează o comandă Windows (cmd) și vede rezultatul |
| `read_skill`, `save_rule` | încarcă un skill; salvează o regulă permanentă |
| `pdfcontrol_*` (MCP) | inventar proiect, citire documente, verificare PDF cu OCR, status job |

**Permisiuni:** citirea în folderul de lucru e liberă. Scrierea, copierea, mutarea, comenzile, citirea în afara
folderului de lucru și verificările PDFCONTROL cer confirmare; în fereastra de confirmare poți alege
„Permite tot de acest tip în conversație”. Varianta **Permite tot, fără întrebări** nu mai întreabă nimic.
Tool-urile nu pot șterge fișiere și nu pot citi `setari.properties` (unde sunt cheile).

Exemplu:

> Am pus un proiect nou: 507123, în Downloads\PRODUCTIE. Folosește skillul productie-projecten, citește
> regulile salvate și procesează-l complet de la zero. Actualizează PROJECT_INFO.md și Pentru_ChatGPT_507123.txt.
> Întreabă-mă punctual dacă lipsește Hoofdregel.

Modelul trebuie să suporte tool calling (GPT-4.1/5, Claude, Qwen 2.5+/3, Llama 3.1+ etc.). Dacă un model local nu
suportă tool-uri, debifează **Tool-uri**.

## Skill-uri, reguli, istoric

Toate stau lângă `LocalChat.jar`, deci merg cu folderul pe stick:

- `skills\<nume>\SKILL.md` — instrucțiuni pentru un tip de lucru (același format ca skill-urile Claude). Un `.zip`
  de skill pus în `skills\` e despachetat automat. Inclus in repository: `pdfcontrol-octop`. `productie-projecten` contine date de productie si se instaleaza doar local din `packaging\skills\` (ignorat de git; Build.ps1 il copiaza in `skills\`).
- `reguli.md` — regulile salvate (de tine sau de model cu `save_rule`); se aplică în fiecare conversație.
  Meniul **Unelte > Reguli salvate** le deschide în Notepad.
- `conversatii\` — fiecare conversație, salvată automat (JSON), cu tot ce au făcut tool-urile.
- `unelte.json` — serverele MCP (format ca la Claude Desktop) și variabilele pentru comenzi. După modificare:
  **Unelte > Repornește serverele MCP**. În căi poți folosi `${app}` (folderul aplicației), `${downloads}`, `${home}`.
- `setari.properties` — setările și **cheile API, ca text simplu**. Nu da fișierul altcuiva.

Conversațiile pot conține texte din fișierele tale (emailuri, documente): ține cont de asta când dai folderul mai departe.

## PDFCONTROL

`pdfcontrol\` e o copie a proiectului, cu Python 3.13 portabil (PyMuPDF) și Tesseract OCR. Proiectele sunt căutate
în `Downloads\PRODUCTIE\<număr>` (se schimbă în `unelte.json`). Comenzile modelului au la dispoziție
`%PDFCONTROL_DIR%`, `%PDFCONTROL_PYTHON%` și `%PDFCONTROL_PRODUCTIE_ROOT%`, de exemplu:

    "%PDFCONTROL_PYTHON%" "%PDFCONTROL_DIR%\mbs_productie_pdf.py" 507123

Ce nu se poate din aplicație: crearea chatului în proiectul ChatGPT al fabricii (ChatGPT nu are API pentru asta;
textul rămâne în `Pentru_ChatGPT_<nr>.txt`), `.xls`/`.doc` vechi, importul în ISAH.

## Probleme frecvente

- **HTTP 401** — cheie greșită sau pentru alt furnizor.
- **HTTP 429** — ruta furnizorului este ocupată. Așteaptă puțin sau alege alt model. Streaming rămâne neschimbat.
- **Eroare de transport SSE** (streaming sau event-stream) — debifează **Streaming**.
- **Eroare care pomenește „tool”** — modelul nu suportă tool-uri: alt model sau debifează **Tool-uri**.
- **MCP: eroare** (în bara de jos) — vezi `unelte.json`; PDFCONTROL trebuie să fie în `pdfcontrol\` lângă aplicație.
- **Toate apelurile HTTPS cad cu `NoSuchAlgorithmException` / "Java nu poate initializa SSL/HTTPS"** - o variabila de mediu Java mostenita (de ex. `JAVA_TOOL_OPTIONS=-Djavax.net.ssl.trustStoreType=Windows-ROOT`, vizibila ca "Picked up JAVA_TOOL_OPTIONS") strica SSL in runtime-ul inclus. Porneste aplicatia cu `Porneste LocalChat.bat` (nu cu `java -jar` direct): launcherul goleste `JAVA_TOOL_OPTIONS`, `_JAVA_OPTIONS` si `JDK_JAVA_OPTIONS` doar pentru acest proces. Daca pornesti manual, ruleaza intai `set JAVA_TOOL_OPTIONS=` in cmd. Ca sa elimini variabila definitiv: Setari Windows > Variabile de mediu (utilizator), sterge-o si redeschide Explorer / reconecteaza-te.

## Recompilare

Codul sursă se dezvoltă în `C:\LocalChat_Build\src\localchat`. `build.bat` compilează cu JDK 17+,
rulează testele UI și apoi actualizează distribuția în `C:\LocalChat`. Păstrează folderul `lib\`
lângă JAR. Versiunea se citește din `VERSION`. Setările, regulile și conversațiile existente se păstrează.

## Appearance and development (1.1.0)

Use the language dropdown in the top-right corner: Nederlands, Română, Español, Polski, English, Türkçe.
The adjacent theme selector switches between Light and Dark immediately. Choices persist across restarts.
UI translation leaves documents, model messages, drafts, filenames and saved conversation content intact.
The version appears in the window title and About menu and comes from the root VERSION file.

Sources live in LocalChat_Build. Run build.bat with JDK 17+ (JAVA_HOME, PATH or a portable JDK in .tools).
Build.ps1 compiles sources and runs the offline UI tests before replacing the sibling LocalChat distribution.
Use build.bat -SkipDeploy to test and package without changing the installed distribution;
use -DistributionPath C:\OtherFolder for a separate portable copy. No API key or network is used in UI tests.
Generated screenshots are placed in build/test-artifacts. Settings and conversation files are not deployed.

The PDFControl package and production-specific skills/documents are intentionally local dependencies, excluded
from Git. To build a complete portable distribution on another PC, provide an approved PDFControl package
in pdfcontrol/ and approved skills in packaging/skills/. Source compilation and UI tests work without them.

Release workflow: implement, update VERSION and CHANGELOG, run build.bat, review staged files for private data,
then commit and push. Never commit API keys, conversation history, runtime packages or production documents.


## Conversații, context și rapoarte (1.2.0)

Discuțiile apar în stânga imediat după prima întrebare. Apasă pe o discuție pentru a o relua;
poți căuta, schimba titlul sau fixa o discuție. Modelul, folderul, ciorna, statisticile și memoria compactată
se restaurează separat pentru fiecare chat. Deschiderea listei sau încărcarea unui chat nu apelează API-ul.
Fișierele vechi din conversatii/ rămân compatibile; consumul istoric necunoscut este marcat explicit.

Indicatorul de context estimează instrucțiunile de sistem, definițiile tool-urilor și conversația care va
fi trimisă. Valorile ~ sunt estimări UTF-8, nu o tokenizare exactă. Configurează limita reală încărcată
în LM Studio sau limita modelului API; 0 înseamnă necunoscut. Limita nu reconfigurează serverul.
Consumul raportat de server este separat: /token afișează ultimul răspuns și totalul conversației.
Fiecare răspuns poate include mai multe cereri datorită tool-urilor. Datele absente sau întrerupte sunt parțiale;
tokenii de cache sunt afișați separat și nu sunt adunați de două ori în totalul de intrare OpenAI.

Comenzi locale (numele rămân identice în toate limbile; descrierile sunt traduse):

| Comandă | Acțiune |
| --- | --- |
| /help | Lista comenzilor |
| /status | Sesiunea, modelul și folderul curent |
| /model custom:nume | Schimbă furnizorul/modelul; acceptă openai, anthropic și custom |
| /model reset | Modelul implicit al furnizorului |
| /new Titlu | Discuție nouă |
| /list text | Caută discuții și afișează ID-urile scurte |
| /switch ID | Încarcă o discuție |
| /resume [ID] | Reia discuția anterioară sau una indicată |
| /title Titlu | Redenumește discuția |
| /pin | Fixează sau desprinde discuția |
| /history | Statistici despre mesaje și tool-uri |
| /token | Estimarea contextului și consumul raportat |
| /context 64000 | Setează limita contextului pentru estimare |
| /compact | Cere modelului un rezumat al istoricului vechi |
| /stop | Oprește generarea sau compactarea |
| /skills | Skill-urile efectiv instalate |
| /connectors | Starea conectorilor MCP configurați |

/compact face o cerere API folosind modelul curent, iar consumul ei aparține aceluiași chat.
Păstrează ultimele două schimburi și toate mesajele originale pe disc. Rezumatul se aplică doar dacă
reduce contextul și nu se transferă în alt chat. Rezultatul trebuie verificat când deciziile sunt importante.
Comenzile de inspectare și navigare nu trimit conținut modelului.

Fișierele existente găsite în rezultatele tool-urilor, în folderul de lucru, apar în zona Rapoarte și fișiere.
Poți deschide raportul, folderul lui sau salva o copie; suprascrierea unei copii existente cere confirmare.
Nu se deschid automat căi inventate în textul modelului.

Istoricul mare este rezumat în fragmente, cu un buget de ieșire și memoria intermediară rezervate în limita
configurată. Toate cererile de compactare intră în statisticile acelui chat. Dacă o etapă eșuează, rezumatul
activ anterior rămâne valabil. Cererile normale estimate peste limita configurată sunt oprite înainte de API.


## Compactare automată (1.3.0)

În panoul din stânga setează limita reală de context, activează Compactare automată și alege pragul procentual.
Pragul implicit este 70% (configurabil între 30% și 95%); opțiunea este dezactivată implicit și se salvează per chat.
De exemplu, la un context configurat de 64.000, pragul de 70% înseamnă aproximativ 44.800 de tokeni.
Limita 0/necunoscută nu declanșează autocompactarea. Configurarea limitei nu schimbă setarea din LM Studio.

Verificarea se face înainte de trimiterea unui mesaj. Sunt rezumate doar schimburile vechi eligibile;
instrucțiunile de sistem, definițiile tool-urilor și ultimele două schimburi rămân. Dacă acestea ocupă singure
prea mult context, trebuie ajustată limita sau ales un model cu context suficient.
După compactare, mesajul încă neschimbat se trimite o singură dată. Dacă îl editezi, apeși Stop sau rezumatul
eșuează, nu se trimite automat. Compactarea consumă tokeni cu modelul curent, în statisticile aceluiași chat.
Nu pornește la simpla încărcare a unei discuții și nu întrerupe o operație activă pentru a o rezuma pe ascuns.
Cereri ulterioare dintr-o buclă de tool-uri sunt oprite dacă depășesc limita estimată, păstrând pașii executați.


## Gestionare și context (1.4.0)

Butonul − șterge conversația după confirmare, mutând fișierul în conversatii/deleted pentru recuperare manuală.
Click dreapta pe un chat: Arhivează/Restaurează, Exportă chat JSON, Șterge. Bifa Arhivate schimbă lista afișată.
Unelte → Exportă toate chaturile creează un ZIP cu JSON pentru fiecare chat activ sau arhivat, fără cele șterse.
Exporturile includ istoricul integral, ciorna și rezumatul. Nu includ cheile din setari.properties.
Pentru recuperare, copiază fișierul JSON în conversatii și repornește aplicația.

Unelte → Salvează setările și modelul implicit (Ctrl+S) păstrează local cheia/API-ul, lista de modele,
folderul ales și modelul implicit. La pornire sau într-un chat nou se folosește acest model; reluarea unui chat
restaurează modelul acelui chat. Cheile rămân în fișierul local setari.properties și nu se includ în Git.

Verifică contextul modelului citește /api/v1/models din LM Studio, cu fallback la /api/v0/models.
Documentație: https://lmstudio.ai/docs/developer/rest/list . Nu încarcă modelul și nu trimite mesaje.
Maximul teoretic și contextul instanței încărcate se afișează separat. Limita încărcată detectată este folosită
pentru estimare și autocompactare; doar maximul teoretic nu setează automat limita. Dacă sunt mai multe instanțe
și ID-ul ales nu identifică una singură, se folosește conservator cea mai mică limită încărcată.
Metadatele sunt memorate local per server/model. Din 1.5.0 se citesc automat după stabilizarea selecției
și periodic (o dată pe minut); butonul manual poate forța actualizarea. Încărcarea unui chat nu generează
răspunsuri sau compactări. Alte servere pot necesita configurare manuală;
aplicația nu ghicește maximul după numele modelului. Câmpul manual nu modifică serverul.

Bara de jos: procent estimat și detalii la click, model, buget Rapid 1024/Echilibrat 4096/Detaliat 8192,
chat simplu/cu unelte, aprobări. Aceste profiluri limitează ieșirea, nu activează un nivel de reasoning.
Bugetul este redus la spațiul estimat rămas în context. Modelul poate răspunde mai scurt decât bugetul.
Doar citire blochează modificări, comenzi și memorarea regulilor chiar dacă există aprobări anterioare.
Întreabă păstrează confirmările, Permite tot autorizează tool-urile fără întrebări; selecția este explicită.

Căile istorice lipsă sub Downloads/PRODUCTIE sunt rezolvate față de folderul de lucru selectat,
inclusiv când profilul vechi încă există. Căile care există deja au prioritate; verificările de permisiune
rămân active. Erorile vechi rămân în istoricul original și nu sunt transformate în rezultate reușite.


## Interfață compactă și selecții complete (1.5.0)

Lista din stânga afișează titlul conversației; ID-urile rămân doar pentru comenzile /list și /switch.
Click dreapta → Redenumește conversația permite un titlu mai scurt. Bara de jos are controale de 26px,
iar trimiterea și oprirea folosesc pictograme. Un indicator se rotește pe durata generării, a compactării
și a pașilor de unelte și se oprește inclusiv după anulare/eroare. Butonul folderului deschide folderul
din câmpul Folder de lucru și își schimbă imediat numele; calea completă apare la trecerea mouse-ului.

Procentul de context este o estimare: se recalculează la editarea ciornei, la fiecare fragment de răspuns
și la actualizarea periodică de 200ms. Un procent întreg poate rămâne neschimbat pentru răspunsuri scurte.
Citirea automată de metadate face doar GET, nu inferență și nu încărcarea modelului. Schimbarea modelului
are debounce de minimum 750ms; încercările automate sunt limitate la una pe minut per server/model,
inclusiv când serverul nu răspunde. Rezultatele întârziate de la alt model nu se aplică profilului curent.
Serverele care nu raportează contextul încărcat rămân necunoscute până la configurarea manuală;
maximul teoretic nu este prezentat ca limită efectivă a instanței.

Unelte → Salvează setările și modelul implicit memorează și profilul de răspuns, promptul de sistem,
streaming, unelte, stilul de aprobare și opțiunile/pragul autocompactării. Se restaurează la pornire și
în chat-uri noi. Un chat reluat își păstrează propriile mesaje, ciornă, model, folder și compactare.

Fișierele create cu succes de unelte și rapoartele generate de PDFControl sunt deja scrise pe disc în
destinația operației. Salvează o copie este opțional. Un răspuns text nu devine fișier fără o cerere de
creare a fișierului, iar confirmările operațiilor rămân cele stabilite prin modul de aprobare ales.


## PDFCONTROL complet (1.6.0)

Selectează folderul proiectului, apoi apasă **PDFCONTROL** lângă editor sau
**Unelte → PDFCONTROL: operații directe…**. Panoul folosește motorul original,
fără o cerere către model, și este tradus în toate cele șase limbi. Selectează:

- Verifică desenele: controlul original, desene marcate și RAPPORT.pdf.
- Extrage desenele: separarea planșelor dintr-un PDF și identificarea V/W.
- Verifică/completează perechile V/W: copiază numai armarea confirmată de referința reală.
- Compară revizii: selectează întâi PDF-urile vechi, apoi cele noi; primești PDF-urile
  Vergelijking_OUD_NIEUW și Verschillen_OUD_NIEUW, cu marcajele motorului original.
- Flux complet: extragere, perechi, control și raport PDF cu anexele disponibile.
- Regenerează raportul: indică ID-ul unei lucrări terminate pentru un raport nou.

Fișierele trebuie să fie sub proiectul de șase cifre din rădăcina PRODUCTIE configurată
în conector. Sursele sunt copiate într-o lucrare izolată și verificate prin SHA256.
Rezultatele se salvează automat în proiect/Controle/Octop-PDFCONTROL/<job_id>/;
butonul Deschide raportul și lista de rapoarte din chat deschid fișierele existente.
Nu este necesară salvarea manuală a rezultatelor. Panoul oferă progres și anulare.

În chat poți cere, de exemplu:

> Pentru proiectul 507XXX, execută fluxul complet PDFCONTROL pentru PDF-urile din
> subfolderul Desene. Inventariază întâi fișierele. Urmărește jobul până la final
> și oferă RAPPORT.pdf și desenele marcate; fără raport text în locul PDF-ului.

> Compară cu PDFCONTROL proiectul 507XXX: vechile PDF-uri din Revizia_A cu cele
> noi din Revizia_B. Oferă PDF-urile comparației și diferențelor cu marcaje vizibile.

Înlocuiește 507XXX cu numărul real. Modelul trebuie să suporte apeluri de unelte;
panoul direct rămâne disponibil independent de capabilitățile acestuia.
Joburile se urmăresc prin pdfcontrol_job_status, iar artefactele sunt paginate.
Istoricul conversației păstrează legăturile către rezultatele operațiilor directe.

Perechile neconfirmate și identitățile ambigue sunt semnalate pentru verificare,
nu completate prin presupuneri. Un job terminat confirmă execuția, nu aprobarea
tehnică sau transferul pe server. Raportul original păstrează filtrarea anexelor
și plafonul motorului (150 de planșe); include implicit planșele cu probleme.
Sursele nu sunt modificate, iar configurația internă și regulile motorului nu
sunt reconstruite de model. Anularea păstrează rezultatele deja produse.

### Build cu motorul privat

Sursele integrării sunt în integration/. Motorul și runtime-ul existente trebuie
restaurate separat în pdfcontrol/ (excluse din Git). integration/sync_engine.py
sincronizează modulele originale din C:/PDFCONTROL și verifică manifestul SHA256;
poate primi --original pentru altă instalare. Nicio regulă sau desen privat nu
este publicat în repository. Build.ps1 execută testele Java și testele reale MCP
pe PDF-uri sintetice înainte de instalare. Regresiile originale suplimentare se
execută local folosind testele din instalarea PDFCONTROL, fără a le publica.


## Furnizori cu nume și context API (1.7.0)

Alege protocolul din Furnizor (API custom pentru NVIDIA/OpenAI-compatible sau API
Anthropic pentru un server care acceptă acel protocol), completează URL-ul, cheia
și modelul, apoi apasă **Salvează furnizorul…** și scrie numele dorit. Noul nume
apare direct în lista Furnizor. Poți salva mai multe conturi ale aceluiași serviciu.
Același nume actualizează profilul existent; un nume nou creează un profil separat.
Fiecare păstrează cheia, URL-ul, modelul și lista de modele. **Încarcă modele**
citește catalogul profilului selectat. Setările/modelul implicit se salvează în
continuare prin Unelte; conversațiile reluate păstrează profilul propriu.

Exemple de URL-uri: https://api.gonkarouter.io/v1 și
https://integrate.api.nvidia.com/v1 . Cheile rămân numai în setari.properties,
nu în conversații, exporturi sau Git. Profilul fără cheie nu împrumută cheia altui
profil. Un răspuns HTTP 401 indică autentificare nereușită; un catalog HTTP 200
fără câmpuri de context indică metadate absente, nu o limită zero.

Inspecția contextului folosește numai GET pentru toate protocoalele. Pe servere
locale păstrează citirea nativă LM Studio, cu fallback la catalogul standard;
serverele externe sunt citite prin <base>/models. Nu face inferență și nu încarcă
modelul. Recunoaște câmpurile numerice context_length, max_context_length,
context_window, max_model_len și limitele de intrare explicite. Un maxim declarat
sau o limită de ieșire nu devine automat context încărcat. Nu deduce limite din ID.

GonkaRouter și NVIDIA nu comunicau contextul în catalogul autentificat verificat
la 20 octombrie 2026. Pentru GonkaRouter, **Aplică buget recomandat** configurează
explicit un buget local conservator de 180000 tokeni, sub limita de intrare de
aproximativ 200K descrisă la https://gonkarouter.io/pricing . Nu este context
confirmat de API. Pentru alte servicii poți configura manual un buget verificat
pentru modelul/ruta folosită. Procentajul estimat și autocompactarea se raportează
la bugetul local; alegerea lui nu modifică serverul. Valorile introduse manual
nu sunt șterse când catalogul nu comunică limite.


## Catalog, disponibilitate și capabilități (1.8.0)

**Încarcă modele** citește catalogul API și deschide lista detaliată. Poți reveni
la ea prin **Unelte → Catalog modele**, fără a declanșa automat teste. Bifa
**Testează la încărcarea listei**, memorată per furnizor, pornește teste pentru
modelele netestate/expirate când soliciți explicit încărcarea listei. Pornirea
aplicației, reluarea chaturilor și actualizările GET nu pornesc teste de inferență.

Testele trimit doar un mesaj sintetic scurt (maximum 128 tokeni de ieșire), fără
conversație, documente sau uneltele aplicației. Consumă tokeni API și sunt afișate
separat de consumul chatului. Sunt maximum două cereri simultane, pornite la cel
puțin 1,5 secunde distanță; HTTP 429 introduce o pauză de 30 secunde. Poți opri
lotul. Un timeout ori o cerere de test incompatibilă nu declară modelul inexistent.
HTTP 403/404 indică acces indisponibil pentru cont la acel test; HTTP 401 oprește
lotul. Un HTTP 200 fără răspuns final este afișat distinct. Un identificator de
model diferit în răspuns este semnalat, iar GonkaRouter primește No-Fallback la
probe. Testul nu garantează calitatea răspunsurilor sau funcționarea pe orice input.

Modelele care au răspuns apar primele în catalog și în lista de selecție după
închiderea acestuia. Filtrul **Doar modele care au răspuns** ascunde restul.
Accesul este memorat separat per profil, URL, protocol și amprentă de cheie,
în model-tests/, cu expirare după 24 de ore. Cheia și răspunsurile de eroare cu
identificatori de cont nu se scriu în aceste rezultate. Un model inaccesibil
rămâne vizibil pentru diagnostic/retestare; catalogul nu îl selectează în locul
tău și nu schimbă automat modelul unui chat reluat.

Pictogramele sunt: ochi = imagini, ciocan = apeluri de unelte, bec = raționament.
Culorile arată capabilități declarate de API/documentație; ? înseamnă informație
absentă, iar bara oblică înseamnă false explicit din API. Un test de răspuns simplu
nu verifică imaginile sau raționamentul. **Testează uneltele** solicită o funcție
fictivă și verifică dacă modelul o returnează; funcția nu se execută. Capabilitatea
vizuală a modelului nu adaugă un flux de atașare de imagini în LocalChat.

Pentru deepseek-ai/deepseek-v4.1-flash pe NVIDIA, documentația modelului precizează
1048576 tokeni și imagini/unelte/raționament:
https://docs.api.nvidia.com/nim/reference/nvidia-deepseek-v4_1-flash . Acest maxim
publicat este separat de contextul rutei, absent din catalogul contului. Butonul
**Aplică buget recomandat** poate seta explicit un buget local conservator de
131072 tokeni; nu configurează serverul și nu dovedește o limită a contului.
Modelele fără informații rămân necunoscute până la o sursă sau configurare manuală.

În stânga, consumul API cumulativ și ultimul tur încheiat sunt distincte de
ocuparea estimată a contextului. Un „~?” în cerc indică buget local necunoscut,
chiar dacă API-ul a raportat tokenii consumați. Estimările nu înlocuiesc usage
raportat, iar usage absent este afișat ca necunoscut, inclusiv după EOF/anulare.

Capabilitățile documentate pentru Muse Glimmer, Gemma 4, Nemotron, Laguna și Step 5 sunt incluse cu sursele lor oficiale. Cifrele publicate ca 1M/256K/131072+ își păstrează eticheta originală; nu sunt prezentate drept limite exacte ale API-ului. Filtrul Doar cu unelte cere o capabilitate declarată sau un apel de test verificat. Testele de unelte sunt păstrate separat: un test de unelte nereușit nu șterge disponibilitatea confirmată pentru chat.

## Procent de context live (1.8.1)

Când bugetul local este zero și există o recomandare documentată sau metadate de
context, LocalChat inițializează automat un buget conservator, etichetat „buget
recomandat automat”. Pentru NVIDIA Muse Glimmer este 131072 tokeni. Această regulă
înlocuiește necesitatea de a apăsa manual „Aplică buget recomandat” din 1.8.0.
Bugetul nu configurează serverul și nu confirmă contextul real al rutei API.
Valorile manuale pozitive rămân neschimbate, separat per model/furnizor; modelele
fără informații rămân cu „~?” până la configurare. Limitele cunoscute ale API-ului
restrâng bugetul automat. Încărcarea unui chat nu generează răspunsuri sau compactări.

Procentul estimat are două zecimale și se actualizează în timpul streamingului și
după fiecare rezultat de unealtă. Cu streaming oprit, textul devine disponibil
numai la primirea răspunsului complet. Tokenii interni de reasoning și usage
facturat devin cunoscuți numai când API-ul îi raportează; nu sunt inventați din
animația de activitate. Consumul API cumulativ rămâne separat de procent.

## Atașamente și drag-and-drop (1.9.0)

Apasă agrafa de lângă „Conversație nouă” pentru selecția multiplă de fișiere și
foldere sau trage-le din Explorer peste zona mesajului ori conversației. Selecția
apare deasupra casetei de text; „×” elimină referința, fără a șterge fișierul.
Poți atașa maximum 20 de referințe per mesaj. Calea completă apare în tooltip.

Exemplu: selectează desenele PDF și lista XLSX, apoi scrie „Verifică desenele cu
PDFCONTROL și compară articolele cu lista atașată”. Uneltele trebuie activate.
Fără text, Trimite cere analiza fișierelor/folderelor selectate. Referințele sunt
locale: selectarea nu citește întregul conținut, nu încarcă recursiv un folder și
nu apelează modelul. După trimitere, modelul poate cere citirea cu uneltele reale
pentru PDF, DOCX, XLSX/XLSM, MSG și text. Conținutul citit de unelte poate ajunge
la API-ul modelului selectat ca rezultat de unealtă. Pentru imagini/binare, simpla
selectare nu adaugă trimitere vizuală multimodală sau un cititor nou: se aplică
formatele acceptate de uneltele existente.

Fișierele selectate explicit, chiar în afara folderului de lucru, sunt autorizate
pentru citire în conversația curentă; un folder selectat autorizează citirea
conținutului său. Aceasta nu schimbă aprobările pentru scrieri sau comenzi. Un
fișier atașat nu oferă acces automat la vecinii săi. Setările cu cheile API rămân
blocate inclusiv când sunt într-un folder selectat. Referințele trimise rămân
valabile la continuarea chatului; ciorna cu selecțiile nestrimise se salvează
separat per conversație și este refăcută după un eșec fără răspuns util.
Exportul unui chat include referințele locale, nu copiile documentelor.

## Interfata romana fara diacritice (1.9.1)

Meniurile, butoanele, dialogurile, mesajele de stare/eroare si etichetele generate
de uneltele LocalChat folosesc litere normale in romana. Limba se numeste „Romana”
in selector; codul ro si preferinta salvata raman aceleasi. Celelalte limbi isi
pastreaza traducerile si caracterele proprii. Textele noi fara traducere sunt
normalizate ca sabloane in romana, inainte de inserarea valorilor dinamice.

Fisierele si continutul utilizatorului nu se convertesc: numele, caile, textele
citate, documentele si conversatiile existente isi pastreaza exact caracterele.
Aceasta schimbare priveste textele proprii interfetei, nu rescrierea istoricului
sau modificarea raspunsurilor libere generate de model.

## Context protejat inaintea fiecarei cereri (1.10.0)

Cu autocompactarea activa, LocalChat verifica atat intrebarea noua, cat si fiecare
pas care urmeaza unui rezultat de unealta. Rezerva loc pentru raspuns si o marja
de siguranta. Daca este necesar, rezuma mai intai memoria in fragmente, apoi
verifica din nou incadrarea si continua aceeasi intrebare. Intrebarea curenta este
pastrata exact, iar istoricul original, inclusiv rezultatele complete ale
uneltelor, ramane in arhiva. Vederea trimisa modelului este separata.

Numarul real de tokeni de intrare raportat de API calibreaza estimarile pentru
profilul/modelul selectat. Ultima valoare cunoscuta este pastrata per chat;
cresterea prin rezultate noi de unelte este planificata conservator, separat de
consumul facturat. Ancora este valabila numai pentru acelasi model, sistem,
definitii de unelte si memorie. Procentele sunt in continuare estimari ~, nu o
promisiune ca API-ul ofera un tokenizer sau o limita verificata pentru cont.

Compactarea foloseste modelul curent si consuma tokeni; consumul este inclus in
statistici. Nu executa unelte operationale si nu reia scrierile/comenzile deja
terminate. Stop, esecul rezumarii sau modificarea ciornei inainte de prima
trimitere opresc continuarea automata. O intrebare prea mare pentru context nu
este trunchiata in tacere. Cand limita este necunoscuta, configureaza un buget
verificat; cand autocompactarea este oprita, o cerere care nu incape este blocata.

## Lista completa de comenzi

Tasteaza `/` in caseta mesajului: lista se deruleaza cu rotita mouse-ului si cu
sagetile Sus/Jos. Enter alege comanda; Esc inchide lista. Comenzile care cer
parametri se insereaza in caseta pentru completare. Celelalte se executa la
selectie. Shift+Enter continua sa insereze un rand nou. `/help` afiseaza lista
integrala in chat. Dark si Light aplica fundal, text si selectie cu contrast.

| Comanda | Functie |
| --- | --- |
| `/status` | Starea, modelul si folderul curent |
| `/model provider:model` | Model; fara argument afiseaza selectia curenta |
| `/new [titlu]` | Conversatie noua |
| `/stop` | Oprire |
| `/token` | Context estimat si consum API |
| `/history` | Statistici |
| `/compact` | Compactare manuala |
| `/list [filtru]` | Lista conversatiilor si ID-uri pentru navigare |
| `/switch ID` | Deschide conversatia |
| `/resume [ID]` | Reia conversatia anterioara sau cea indicata |
| `/title [titlu]` | Redenumire |
| `/pin` | Fixare/desprindere |
| `/skills` | Skill-uri instalate |
| `/connectors` | Starea conectorilor MCP |
| `/context numar` | Bugetul local de context |
| `/archive` | Arhivare/restaurare |
| `/continue` | Continua intr-o conversatie noua (predare + arhivare) |
| `/export` | Export JSON |
| `/delete` | Stergere recuperabila, cu confirmare |
| `/attach` | Selectie de fisiere/foldere |
| `/folder` | Deschide folderul de lucru |
| `/pdfcontrol` | Panoul operatiilor PDFCONTROL |
| `/settings` | Salveaza explicit setarile si modelul implicit |
| `/autocompact on`, `off` sau `70` | Activeaza, dezactiveaza sau seteaza pragul 30-95% per chat |
| `/help` | Lista completa |

Lista contine functii implementate in LocalChat. Functii specifice altor
aplicatii, precum animale de companie sau obiective programate, nu sunt simulate.

## Chat fara diacritice si buget pentru modele noi (1.10.1)

In limba Romana, inclusiv raspunsurile modelelor si conversatiile vechi se
afiseaza fara diacritice. Arborii de directoare folosesc caractere obisnuite,
de exemplu +-- in loc de colturi si linii Unicode care pot aparea ca patratele.
Originalul este pastrat: JSON-ul conversatiei si mesajele trimise modelului nu
sunt convertite, iar fisierele si caile folosite de unelte raman intacte.
Click dreapta in chat permite copierea afisarii simplificate sau a textului
original al selectiei. Pentru o cale de fisier cu diacritice, foloseste
Copiaza textul original. Schimbarea limbii reface afisarea din original, fara API.

Cand un model nou nu are metadate sau context documentat, aplicatia foloseste
un buget local initial de lucru de 32768 pentru procent si protectia contextului.
Interfata arata explicit ca limita reala API este necunoscuta. Bugetul local nu
configureaza serverul si nu garanteaza limita acceptata de cont; il poti ajusta.
Datele cunoscute ulterior inlocuiesc bugetul de lucru, iar bugetele manuale
pozitive raman separate per model. /context 0 dezactiveaza explicit folosirea
unei limite locale cunoscute, caz in care procentul ramane necunoscut.
Aceasta regula inlocuieste mentinerea automata la zero pentru modelele fara date.

Favorite modele: apasa steluta de langa selector sau foloseste butonul din catalog. Modelele favorite apar primele; filtrul Doar favorite restrange catalogul. Favoritele sunt locale per furnizor si URL si nu modifica modelul implicit (Unelte > Salveaza setarile si modelul implicit).

Motor propriu PDFCONTROL: sursa autoritara este LocalChat_Build/pdfcontrol. Buildul normal verifica manifestul acestei copii si o distribuie in LocalChat/pdfcontrol; nu citeste si nu suprascrie din C:/PDFCONTROL. Importul originalului este o migrare explicita prin integration/sync_engine.py --package <folder> --import-original <sursa>, niciodata un pas automat. Motorul privat si cataloagele nu se publica in Git.


## Markdown, copiere si rapoarte in chat (1.10.3)

Raspunsurile asistentului afiseaza titluri, text ingrosat/cursiv/taiat, citate,
liste, tabele si cod. Formatarea se actualizeaza in streaming si la reluarea
conversatiei; continutul original din JSON si cererile API ramane intact.
Butonul Copiaza raspunsul copiaza ultimul raspuns ca Markdown original.
Click dreapta > Copiaza textul afisat copiaza selectia fara marcajele ascunse;
Copiaza textul original pastreaza inclusiv caile reale cu diacritice.
Fara selectie, cele doua actiuni copiaza conversatia afisata integral.

PDF-urile existente din rezultatele uneltelor apar in conversatie cu actiuni
Deschide raportul, Salveaza o copie, Copiaza fisierul si Copiaza calea.
Copiaza fisierul permite lipirea PDF-ului in Explorer. Nu sterge originalul.
Actiunile reapar la reluarea chatului, fara inferenta. Accesul verifica din nou
existenta fisierului si folderul de lucru curent. Nu afisa PDF-uri din lucrari
PDFCONTROL pending/running/failed/cancelled sau fara livrare verificata.

Controlul desenelor livreaza RAPPORT.pdf original si desenele marcate disponibile.
Compararea versiunilor vechi/noi livreaza Vergelijking_OUD_NIEUW.pdf si PDF-urile
cu diferente disponibile. V/W sunt tipuri de desen, nu versiuni vechi/noi.
Exemplu de cerere: Verifica toate PDF-urile sursa ale proiectului 505417 din
Controle/Atasamente_nou_2026-10-19 cu PDFCONTROL. Genereaza raportul PDF original,
cu anexele disponibile, salveaza-l in proiect si pune-l in chat. Explica limitarile.
Pentru comparare: Compara desenele vechi din <folder vechi> cu cele noi din
<folder nou>, proiectul 505417. Genereaza PDF-ul vizual OUD/NIEUW cu marcaje.

Compactarea manuala si automata lucreaza pe fragmente. Daca rezumatul este prea
lung, incearca de maximum trei ori cu limite mai stricte. Un raspuns gol poate
primi o rezerva de iesire mai mare, pastrand rezumatul vizibil limitat.
Istoricul integral, intrebarea exacta si ciorna sunt protejate la esec sau Stop.
Un istoric care depaseste bugetul poate ajunge la protectia automata inaintea
primei inferente normale, daca autocompactarea este activa. Limita locala nu
este o confirmare a limitei acceptate de furnizor.


## Status si raport complet PDFCONTROL (1.10.4)

VORM DEFINITIEF si DEFINITIEF sunt echivalente in predicatul comun de status,
inclusiv la celulele obisnuite, nu numai la cartusul MBS Specials. Sunt acceptate
variante de spatiere/majuscule si VORMDEFINITIEF; NIET DEFINITIEF, CONCEPT,
VOORLOPIG si TER CONTROLE raman nefinale. Se citeste celula de status curenta,
nu o mentiune din legenda sau istoricul reviziilor.

Controlul si regenerarea prin conector folosesc raportul complet al motorului:
tabele pentru toate desenele selectate, controale executate inclusiv OK si anexele
disponibile, cu limita de siguranta originala a numarului de anexe. Numarul
neconformitatilor se calculeaza independent de numarul desenelor incluse.
Raportul pastreaza limitarile de catalog/fabrica si nu reprezinta o aprobare de
productie. Optiunea originala a motorului pentru un raport doar cu probleme
ramane disponibila pentru utilizarea separata a motorului.


## Card PDF si previzualizare in dreapta (1.11.0)

Fiecare PDF existent descoperit in rezultatele uneltelor are un card in conversatie,
cu nume, iconita PDF, dimensiune, butonul Previzualizeaza si meniul de actiuni.
PDF-urile livrate si verificate de PDFCONTROL deschid automat panoul din dreapta
la terminarea operatiei. Un click pe card permite redeschiderea ulterioara.
Cardurile reapar la reluarea conversatiei, fara apel API si fara citirea automata
a rapoartelor vechi. Panoul se goleste cand schimbi conversatia sau folderul.

Panoul afiseaza o singura pagina la un moment dat, cu navigare, numar de pagina,
potrivire la latime si zoom 50-200%. Bara dintre chat si PDF poate fi redimensionata.
Butoanele cu iconite permit salvarea unei copii, deschiderea externa si copierea
fisierului pentru Explorer. Inchiderea panoului reda spatiul conversatiei.

Previzualizarea foloseste Python/PyMuPDF din copia proprie PDFCONTROL, intr-un
proces local separat, cu limite de timp si rezolutie. Nu trimite PDF-ul modelului,
nu modifica originalul si nu consuma context sau tokeni. Rapoartele invalide,
criptate ori inaccesibile au mesaj de eroare si optiune de deschidere externa.
Interfata este tradusa in toate cele sase limbi si adaptata ambelor teme.


Iconitele din antet sunt functionale: meniul cu trei puncte permite redenumire,
fixare, arhivare, export JSON, compactare si copierea raspunsului. Iconita de
reglaje ofera modelul, profilul de raspuns, aprobarile, uneltele si autocompactarea.

Panoul PDF pastreaza mai multe taburi, fiecare cu inchidere separata. Plus deschide
selectorul pentru alt PDF din folderul de lucru. Iconita de marire foloseste tot
spatiul chatului, apoi restabileste impartirea. Iconita de panouri si Ctrl+Shift+B
ascund/reafiseaza taburile fara sa le inchida. Schimbarea conversatiei sau a
folderului goleste toate taburile. Pozitia paginii si zoomul sunt separate per tab.

### Clipboard in caseta de mesaj

Ctrl+V, Shift+Insert si click dreapta > Lipeste accepta text, fisiere copiate din Explorer si capturi din clipboard. Textul inlocuieste selectia curenta. Capturile sunt salvate ca PNG in `atasamente_clipboard/` si atasate la ciorna; eliminarea atasamentului nu sterge fisierul. Selectia nu apeleaza modelul si nu trimite automat pixelii ca intrare vizuala. Sunt pastrate limita de 20 de atasamente si blocarea atasarii in timpul generarii. Imaginile au limita de 16 milioane de pixeli.

La erori explicite HTTP 502/503/504, LocalChat reincearca acelasi apel API de maximum trei ori, cu asteptare scurta si Stop activ. Compactarea reincearca fragmentul curent, fara unelte operationale; cererea normala pastreaza rezultatele uneltelor deja executate. Un raspuns partial intrerupt nu este reluat automat. Dupa esec, memoria completa precedenta, istoricul si ciorna sunt pastrate.

Click pe indicatorul de context din bara de jos deschide un panou live cu procent, bara segmentata si categoriile Sistem, Unelte si Conversatie. Valorile ~ sunt estimari ale contextului activ pentru cererea urmatoare, inclusiv ciorna. Consumul API este disponibil separat prin extindere; o limita necunoscuta nu este afisata ca 0%. Panoul se inchide cu Escape, click in afara sau inca un click pe indicator.

Panoul de context este un card compact, de 360 px latime, cu colturi rotunjite si suprafata explicita Dark/Light, inclusiv la prima deschidere dupa pornire. Sectiunea API se extinde printr-o iconita vectoriala.

Caseta de mesaj este mai inalta implicit. Trage separatorul dintre raspunsuri si mesaj pentru redimensionare: minimum 96 px cand spatiul permite, maximum egala cu zona vizibila a raspunsurilor. Dimensiunea aleasa este memorata; o fereastra mai mica o limiteaza temporar fara a pierde preferinta. Butoanele si bara de stare raman vizibile.

### Memorii locale

Unelte > Memorii locale permite activarea memoriei, controlul preferintelor automate din conversatii cu unelte, inspectarea si editarea intrarilor, stergerea unei intrari sau a tuturor memoriilor. In instalari noi din surse, memoria este implicit oprita. Memoriile sunt in `memorie/memorii.json`, separat de rezumatul pentru compactarea unui chat si de regulile manuale `reguli.md`.

In modul MBS, cand memoria este activa, mesaje precum `Tine minte ca toate conversatiile le facem in limba romana` sunt salvate imediat, local, fara apel API suplimentar. Declaratii de preferinte precum `Prefer rapoarte PDF` se pot retine automat; optiunea pentru conversatii cu unelte controleaza acest caz. Modul doar citire blocheaza salvarea din chat. Interfata de administrare permite adaugari si modificari explicite.

Exemplu de proiect: `Pentru proiectul 505417, retine ca livrarea asteapta confirmare.` Nota se aplica numai proiectului identificat explicit in mesaj, folderul de lucru sau mesajele utilizatorului din chatul curent. Numerele din raspunsuri sau documente nu selecteaza proiectul. Daca proiectul este ambiguu, foloseste administrarea memoriilor pentru a-l alege explicit. `PROJECT_INFO.md` ramane documentul de verificat pentru starea proiectului; memoria nu autorizeaza operatii si nu modifica acest document automat.

Preferintele globale si notele proiectului curent sunt incluse in sistem, in limita bugetului de context, si functioneaza inclusiv cu Tool-uri dezactivate. Conteaza in estimarea contextului si sunt trimise furnizorului API selectat odata cu cererea. Cererile curente explicite au prioritate. Reguli sau preferinte noi nu se deduc din documente ori rezultate de unelte, iar cheile API/parolele sunt respinse. Nu exista procesare retroactiva automata a tuturor chaturilor si nici inferenta ascunsa pentru extragere. Dupa stergerea memoriilor, istoricul nu le recreeaza automat. Regulile manuale, conversatiile si `PROJECT_INFO.md` se gestioneaza separat.

Referinta de produs pentru controalele de memorie: https://developers.openai.com/codex/memories . LocalChat foloseste propriul depozit si propriile setari; memoria Codex este administrata separat de Codex.

## International chat (1.13.0)

`Interface language` controls menus only. `Response language` fixes the language of the model's chat prose, even if the input and older saved preferences use another language. Select `Automatic (by mode)` to follow the current explicit language request, then saved language preferences in MBS mode or the input language in clean Normal mode. Fixed mode intentionally requires changing the selector to change chat language; requested report/file languages, literal paths and project IDs stay separate.

`Translate my message` asks the same inference to prefix its final answer with `> "translated message"`. This is rendered italic and blue, with different readable colors for Dark and Light. Translation is enabled initially in fixed mode and can be switched off. Automatic mode disables the translation control. The model generates this translation, so quality and instruction compliance depend on the selected model; no separate translation service or inference is added. Long input can be labelled as a translated summary; attached file lists and document contents are not echoed as a question translation. Original messages remain unchanged in the archive/API. Selectors and translation are stored per chat; explicit Save settings and default model sets the choices for new chats. Loading a chat does not translate its history or call inference.

The response-length profile defaults to Automatic for new installations/chats without an existing explicit default. It uses explicit `max_output_tokens` / `max_completion_tokens` API metadata when available (including route caps), never context length or a guess from the model name. Unknown output limits use a labelled local working cap of 16000 tokens. Every request remains bounded by free context and safety margin; automatic is not unlimited and does not guarantee a minimum answer length. Existing per-chat fixed profiles retain their indices 0/1/2. The profile tooltip reports the active cap and its provenance.

The conversation mode selector offers **MBS** (tools enabled, project skills, saved rules, relevant persistent memories and PDFCONTROL) and **Normal** (clean general conversation). Normal sends no tool definitions, skill catalog, working-folder identity, saved rules or persistent memories, and captures no new memories. Its editable system prompt is separate from MBS. Fixed response-language selection still applies; Automatic follows the current message language.

Changing mode starts a **fresh active context**. Earlier questions, answers, tool results and compacted memory from the previous mode are excluded from inference, but remain in the visible archive with bookmarks and the unsent draft. Switching back also starts a fresh segment; it does not resume an earlier mode segment automatically. Context counters, manual/automatic compaction and API anchors use only the active segment. The segment and current mode persist per chat: reopening or loading a chat never generates an API answer. Existing Normal chats from older versions receive a fresh segment on first load to remove their inherited MBS persona. Older answers are retained for reading/copying.

Separate model/context metadata GET requests and explicit local UI functions such as opening an existing PDF remain available without inference. The selected mode is stored per chat through toolsEnabled; activeContextStart and contextMode are local archive metadata and never sent to providers.

Fixed response language (1.13.1) omits recognized global conversation-language preferences from the active memory/rules context and puts a short instruction in the selected language first. This does not delete preferences or alter chat history; Automatic in MBS reuses them. Project notes and report/file language requests remain available. This removes conflicting instructions rather than relying only on a final override in a long prompt. Compliance is still a model behavior, not a translation guarantee.

For fixed mode, the wire request also carries a temporary application language control after the current user message (an additional text block in Anthropic format). Original user content remains exact; this control is not written to the conversation archive or used as the retained compaction question. It is counted in context estimates and reattached after compaction, including tool continuations. No additional inference, tool invocation or automatic retry is introduced.

Leading provider `<think>...</think>` content is hidden in ordinary chat rendering and Copy response, including split streaming tags. Raw text remains in JSON and explicit Copy original selections; literal code examples and non-leading tags stay visible. A completed response containing only an explicitly closed technical block produces a visible missing-final-answer message. The selected language applies to the displayed final response; no second model call is used to hide technical text.

In 1.13.2, a blank-line-separated translated quote outside fenced code also ends an otherwise unclosed leading think block. This handles compatible streaming routes that omit the closing tag. The same boundary is used for rendering, ordinary copying and visible-final detection; reloading a saved chat restores its existing answer without inference.

In 1.13.3, both automatic and fixed response modes request the final marker [[LOCALCHAT_FINAL]] through the same temporary control. Automatic includes enabled global language preferences and relevant language-only manual preferences, honoring an explicit current language request first and ignoring old assistant language. Rendering hides an incomplete technical prefix during streaming, then uses the final marker, a known close tag or the legacy quoted boundary. If a completed reply has none of those boundaries, its available text remains visible rather than being discarded as an empty final. Original messages stay intact, and changing themes/loading history preserves the completed state without inference.

### Navigare in conversatii (1.14.0)

Bara subtire din stanga raspunsurilor are un reper pentru fiecare intrebare. Clicul sare la intrebarea respectiva si raspunsurile ei. Hover afiseaza titlul si actiunea de adaugare/eliminare a unui semn de carte. Butonul de navigare din antet listeaza toate intrebarile; cele marcate au o stea. Pe bara focalizata, sagetile navigheaza si B sau Space schimba semnul de carte. Semnele se salveaza numai in conversatia curenta, inclusiv in export, fara a fi trimise modelului. In timpul navigarii manuale, streaming-ul nu muta automat caretul la sfarsit.

Blocul tehnic initial al furnizorului are controlul `Detalii tehnice`, pliat implicit. Clicul deschide/inchide continutul primit. Raspunsul final ramane vizibil, indiferent de limba sau de modul Automat. Continutul ambiguu fara delimitare nu este ascuns ca detaliu tehnic. Deschiderea nu genereaza informatii noi si nu apeleaza API-ul. Originalele, offseturile selectiei si copierea raspunsului final sunt pastrate; detaliile sunt din nou pliate la redeschiderea chatului.

Din 1.14.1, hover pe reper afiseaza un card compact de 320 x 110 px: titlul intrebarii, un extras scurt din raspuns si iconita de semn de carte in coltul dreapta sus. Iconita comuta marcarea fara salt; titlul/extrasul deschid pozitia discutiei. Pana exista raspuns, extrasul provine din intrebare. Aspectul este adaptat explicit temelor Dark si Light.

Din 1.14.1, zona de raspunsuri, editorul de mesaj si panourile de derulare folosesc borduri FlatLaf rotunjite de 14 px. Campurile si butoanele au colturi de 12 px, inclusiv in dialogurile aplicatiei; schimbarea temei pastreaza stilul si limitele de redimensionare.

### Editarea mesajului (1.14.2)

In caseta de mesaj, Ctrl+A selecteaza tot, Ctrl+C copiaza selectia, Ctrl+X o decupeaza, Ctrl+V o inlocuieste cu textul din clipboard. Ctrl+Z anuleaza editarea; Ctrl+Y sau Ctrl+Shift+Z o refac. Sunt disponibile si Ctrl+Insert (copiere), Shift+Insert (lipire), Shift+Delete (decupare). Meniul contextual include Undo/Redo traduse. Lipirea capturilor/fisierelor ramane o atasare locala, conform regulilor existente.

Undo/Redo privesc numai textul ciornei, fara a anula operatii cu fisiere sau executii. Istoricul editarilor este local sesiunii editorului, limitat si resetat la schimbarea chatului ori trimiterea/restaurarea mesajului; nu se serializeaza si nu amesteca textele conversatiilor. Clipboard-ul temporar blocat are reincercari limitate; textul nu este decupat daca nu a putut fi copiat.

### Recuperarea caii rezultatului PDFCONTROL (1.15.1)

Cand modelul omite `engine` din `<run>/engine/checked/resultaten.json`, citirea recupereaza calea numai daca manifestul `job.json` al aceluiasi job done/partial confirma exact fisierul existent, iar manifestul si rezultatul raman in folderul de lucru autorizat. Raspunsul uneltei arata calea ceruta si calea folosita si contine datele citite efectiv, cu acelasi offset/limit. Lipsa dovezilor, o tinta protejata sau o eroare reala de citire raman erori. Nu sunt create copii/aliasuri si nu se reface controlul PDF. Mesajele rosii din istoricul existent raman dovezi ale apelurilor vechi; actualizarea nu le rescrie.

## Modele dupa profil (1.16.0)

Lista de selectie aplica implicit filtrul de profil tuturor furnizorilor, indiferent de pret sau nume. **MBS** afiseaza modele cu suport pentru unelte declarat de API/documentatie sau verificat prin proba. **Normal** permite si modele de chat fara unelte. Modelele de audio, embeddings sau moderare sunt specializate, nu modele de conversatie generala.

In **Unelte > Catalog modele**, debifeaza **Doar modele potrivite profilului** pentru toate intrarile si motivele clasificarii. Modelele necunoscute pot fi testate explicit; lipsa metadatelor nu declara lipsa suportului. HTTP 403/404 este acces blocat per cont, cu expirare/retestare; 429, timeout si erorile temporare nu modifica aptitudinea modelului. Filtrarea nu genereaza inferente, nu sterge favoritele sau modelele si pastreaza selectia curenta, chiar daca este nerecomandata. O evaluare MBS nefavorabila nu blocheaza folosirea modelului in Normal.

## Agenti la cerere si reluarea lucrului (1.16.0)

In **MBS**, poti scrie: `Porneste doi agenti: unul verifica raportul PDF deja existent, celalalt verifica perechile V/W. Nu relansa controlul si nu modifica sursele. Reuneste constatarile.` Sau foloseste `/agents <sarcina>`. Modelul principal imparte cererea in sarcini independente prin `run_agents`; fiecare foloseste furnizorul si modelul selectat, pentru orice API de chat compatibil cu unelte. Nu necesita MiniMax/Qwen sau o lista fixa de furnizori. In Normal nu sunt expuse unelte.

Limite curente, din 1.33.44: maximum 3 sarcini intr-un lot, 2 simultan, 2 loturi distincte pe tura si continuare automata cat timp exista progres. Iesirea fiecarei cereri a copilului urmeaza profilul de raspuns selectat (Rapid, Echilibrat, Detaliat sau Automat) si spatiul ramas in context. Durata grupului este durata cererilor catre furnizor; Stop si protectiile conexiunii raman, iar rezultatele deja finalizate se pastreaza. Bugetul/contextul si permisiunile chatului raman aplicate, iar consumul copiilor se adauga consumului real al conversatiei. Rate limit-ul furnizorului poate limita paralelismul util. Din 1.28.7, pe servere custom (compatibile OpenAI) copiii ruleaza unul cate unul si cererile lor sunt in streaming; setarea `agents.parallelism` (1-3) din fisierul de setari schimba acest lucru. Agentii nu se pornesc pentru simpla discutie despre agenti sau pentru o cerere negativa si nu deleaga recursiv. Stop opreste cererile si uneltele cunoscute; arhivele private sunt in `agent-runs/`, fara credentialele furnizorului.

La «continua», indexul factual local al actiunilor si caile returnate raman disponibile separat de rezumat. Aplicatia opreste repetarea fara progres a citirilor. Pentru fisiere deja copiate, copy_path verifica hashul si omite identicele; diferentele nu autorizeaza suprascrierea. O operatie SMB blocata in Files.copy nu poate fi intrerupta instantaneu, dar anularea nu este declarata succes.

Pentru un build intr-o sesiune fara desktop interactiv se poate folosi `Build.ps1 -SkipDeploy -SkipNativeQA`. Aceasta omite explicit testele cu tastatura/mouse/captura native; nu reprezinta verificare a lor. Buildul implicit pastreaza testele native obligatorii.

### Panoul agentilor

Iconita cu agenti din antet deschide/inchide panoul lateral. Panoul apare automat numai cand `run_agents` porneste efectiv sarcinile; simpla afirmatie a modelului nu creeaza carduri. Cardurile arata modelul, sarcina, starea live si detalii pliabile pentru rezultat sau diagnostic. Panoul arata numai grupul curent, cel mult 18 sarcini. Un grup nou inlocuieste cardurile anterioare, inclusiv cele oprite sau fara rezultat. Istoricul integral ramane in chat si in arhivele private. Reluarea reconstruieste doar ultimul grup din dovezile salvate, fara inferenta. „Opreste tura” opreste intreaga cerere, iar operatiile fara confirmare raman marcate astfel. Panoul PDF ramane disponibil separat.

### Furnizori si propuneri in editor

Langa selectorul Furnizor, `+` salveaza configuratia curenta sub un nume nou. Meniul `…` permite salvarea modificarilor, redenumirea sau stergerea unui furnizor salvat. Redenumirea pastreaza identitatea, modelele si favoritele; stergerea elimina cheia si configuratia proprie, pastrand istoricul. Protocoalele standard raman disponibile ca sabloane.

In MBS, modelul poate prezenta clarificari prin `localchat_interaction`, folosind acelasi context, skill-uri si memorii permise ca raspunsul curent. Formularul afiseaza cel mult trei intrebari, optiuni si raspuns liber. Poti continua sa scrii in editor: textul ramane in asteptare pana trimiti raspunsurile sau inchizi formularul. Nicio optiune nu este preselectata si nicio propunere nu executa singura o operatie. Propunerile sunt generate in tura curenta, fara inferente separate in fundal; memoria permanenta ramane o functie separata, nu antrenarea automata a modelului.

O sugestie discreta poate fi acceptata cu Tab cand editorul este gol; textul poate fi modificat si trimis ulterior cu Enter. Butoanele de sugestie pastreaza textul deja scris si adauga propunerea la el. Ctrl+Z anuleaza inserarea. Formularele partial completate sunt pastrate per chat. Modelul trebuie sa suporte unelte pentru protocolul structurat MBS; pentru raspunsuri clasice exista o preluare locala limitata la confirmari numerotate da/nu explicite. Normal ramane fara unelte si fara memorii MBS.

## Hotfolder, drafturi si notificari (1.19.0)

Folderul de lucru se pastreaza in setari si separat per conversatie. Caile relative pornesc de acolo; drafturile hotfolder folosesc calea absoluta a proiectului, fara repetarea PRODUCTIE.

In **Unelte > Hotfolder proiecte**, activeaza monitorizarea si selecteaza PRODUCTIE (sau foloseste folderul de lucru curent). Calea monitorizata este salvata separat: schimbarea chatului/folderului de lucru nu muta hotfolderul. Monitorizarea functioneaza numai cat LocalChat ruleaza. La prima activare sau schimbarea radacinii se face inventarul existent fara drafturi retroactive. Modificarile ulterioare sunt detectate la aproximativ 10 secunde, dupa cel putin 30 secunde de stabilitate a metadatelor. Inventarul persista intre porniri; la repornire modificarile facute intre timp sunt detectate. Folderele proiectelor au exact sase cifre si sunt copii directe ale hotfolderului.

MSG/EML, PDF/ZIP, CSV/XLS/XLSX, DWG/DXF/IFC si DOCX sunt urmarite inclusiv in subfoldere. Rapoartele generate din PDFCONTROL/Octop-PDFCONTROL, checked, pdfcompare, Rapoarte/Rapporten, jurnalele MD/TXT, fisierele temporare si legaturile in afara proiectului sunt excluse. Detectarea foloseste nume, marime si data modificarii, nu compara revizii tehnice; verificarea continutului apartine procesarii explicite. Copiile cu metadate identice nu pot fi distinse de inventarul de metadate. Erorile de acces sunt afisate fara confirmarea evenimentelor nereusite.

Un proiect nou primeste un chat draft MBS; actualizarile primesc un mesaj de continuare. Actualizarile succesive se grupeaza in draftul nedeschis al proiectului. Un chat activ sau cu istoric/ciorna proprie nu este suprascris: se pregateste un draft separat care citeste PROJECT_INFO.md pentru continuitate. Inventarul si drafturile nu citesc documente, nu folosesc API-ul si nu pornesc copierea pe server. Apasa Trimite dupa verificarea draftului. Crearea unui chat in proiectul ChatGPT al fabricii necesita un conector autorizat disponibil modelului; aplicatia nu pretinde ca un chat local a fost creat in ChatGPT.

Clopotelul din stanga sus arata drafturile necitite si pulseaza discret. Click pe notificare deschide chatul si elimina marcajul necitit. Iconita din coltul chatului sau click dreapta pe conversatie schimba statusul: Draft, In lucru, Partial, Finalizat, Repornit. Trimiterea trece in In lucru; revenirea/Stop/eroarea trec in Partial. Finalizat si Repornit sunt alegeri explicite. Statusul nu garanteaza verificarea tuturor livrabilelor.

Clarificarile modelului sunt afisate intr-un card compact in discutie, cu optiuni text si camp liber. Selectarea unei optiuni nu executa nimic; butonul Trimite raspunsurile trimite alegerile impreuna cu mesajul ramas in asteptare. La mai multe intrebari cardul este derulabil.

## Alegerea fabricii si numere de proiect duplicate (1.20.0)

Configuratia privata `unelte.json` poate include `projectRoots`, o lista de obiecte cu `factory` si `path`. `factory` este numele confirmat al fabricii sau sir gol daca locatia nu dovedeste fabrica. Nu publica aceasta configuratie. Scanarea verifica numai directoarele directe care incep cu numarul exact de sase cifre (limita numerica), nu continutul documentelor. Accesul refuzat si timeoutul raman locatii neverificate; nu sunt dovada absentei proiectului. Numele share-ului si litera unitatii nu atribuie automat fabrica proiectului.

In MBS, la trimiterea unei cereri de proiect, verificarea ruleaza in fundal inaintea modelului, cu timp limitat si suport Stop. Daca exista mai multe locatii sau nu este confirmata fabrica, apare un card compact de alegere in discutie, fara inferenta sau operatii de proiect. Ciorna ramane intacta. Pentru o locatie cu fabrica necunoscuta, confirma separat fabrica; poti scrie o alta fabrica in campul liber. Un proiect nou negasit necesita alegerea radacinii pentru continuare; nu se inventeaza un folder de server existent.

Fabrica si folderul alese se salveaza per chat, sunt reverificate la urmatoarea cerere si au prioritate fata de caile generice din skilluri/memorii. O destinatie ceruta explicit in mesaj poate schimba alegerea; nu se alege prima potrivire cand raman mai multe. Contextul modelului primeste configuratia si scopul confirmat, fara chei API. Aceasta alegere nu reprezinta o aprobare noua de overwrite si nu garanteaza ca exista un catalog pentru fabrica selectata. Modul Normal nu scaneaza reteaua. Cu lista `projectRoots` goala, descoperirea continua prin uneltele obisnuite; preflightul determinist nu este activ.

## Culori de status si activitatea agentilor (1.20.1)

Iconitele chatului folosesc aceleasi culori in lista, coltul chatului, meniuri si notificari: Draft gri-albastrui, In lucru albastru, Partial auriu, Finalizat verde, Repornit mov. Formele si textele pastreaza sensul si fara distingerea culorilor. Paletele sunt adaptate separat pentru Dark si Light.

Iconita Panou agenti pulseaza discret numai cand exista sarcini live puse in coada sau in lucru in conversatia curenta. Insigna arata numarul celor in lucru (sau numarul in asteptare daca niciunul nu ruleaza); tooltipul distinge ambele numere. Incheierea sarcinilor, Stop si schimbarea chatului opresc pulsul. Rezultatele arhivate pastreaza culoarea rezultatului, fara animatie si fara reluarea agentilor. Inchiderea panoului pastreaza indicatorul activ in bara. Animatia nu apeleaza modelul si se opreste la inchiderea ferestrei.

## Carduri interactive de chat (1.21.0)

Intrebarile apar in carduri imediat deasupra casetei de mesaj: alege o varianta sau bifeaza mai multe actiuni independente, adauga optional un raspuns propriu si apasa **Trimite raspunsurile**. Nu exista optiuni preselectate. Textul scris intre timp in editor ramane editabil si este inclus doar la trimiterea explicita.

Pasii urmatori propusi pe baza progresului, procedurii skillului si regulilor relevante sunt tot optiuni selectabile, cu alternativa libera. Alegerea nu modifica automat ciorna si nu executa nimic. Tab in editorul gol poate accepta optional prima sugestie ca text editabil, anulabil cu Undo. Modelele sunt instruite sa foloseasca `localchat_interaction`; pentru anumite intrebari clasice exista recuperare locala fara o cerere API suplimentara. Aceasta nu garanteaza respectarea instructiunilor de catre orice model.

## Coada, hotfolder si notificari locale (1.22.0)

In timpul raspunsului poti scrie mesajul urmator, lipi o captura sau trage fisiere peste chat/editor. Apasa Trimite pentru a-l adauga in coada; indicatorul de langa Trimite permite reluare, editare sau eliminare. Mesajele pornesc pe rand dupa raspunsuri reusite. Stop, erorile, o intrebare in asteptare, o ciorna nestrimisa sau schimbarea contextului pun coada in pauza. Redeschiderea aplicatiei/chatului nu trimite mesaje automat.

Clopotelul este sus-dreapta, langa Tema. **Unelte > Hotfolder proiecte** activeaza urmarirea folderului ales la **Folder de lucru**. Nu exista o radacina PRODUCTIE fixa in cod. Prima scanare stabileste baza; scanarile urmatoare pregatesc doar drafturi si notificari pentru proiectele directe cu numar de sase cifre. Nu pornesc modelul. Monitorizarea functioneaza numai cat timp LocalChat este deschis; schimbarea folderului muta urmarirea. Fisierele sunt detectate prin marime/data, nu prin citirea continutului.

**Unelte > Notificare lunara cataloage** pregateste o singura notificare/chat draft la prima utilizare MBS a fiecarei luni. Descarci listele noi si pornesti tu compararea din draft. Cataloagele fiecarei fabrici si arhivele lor sunt date private. Instrumentul local `pdfcontrol/catalogue_update.py` ofera previzualizare, comparatie si aplicare cu arhiva; codurile absente necesita verificare explicita.

Daca un furnizor scrie apelurile de unelte ca XML in raspuns, aplicatia cere cel mult de doua ori formatul nativ. XML-ul nu se executa. Costul eventualelor cereri suplimentare intra in consumul chatului; daca modelul continua sa greseasca, tura se opreste cu istoricul pastrat.

## Chaturi simultane (1.23.0)
In timpul unei executii, selectarea altui chat sau „Conversatie noua” deschide o fereastra separata din aceeasi aplicatie. Chatul care lucreaza ramane bold si colorat in sidebar. Selectarea unui chat deja deschis focalizeaza fereastra lui. Fiecare fereastra are propriile mesaje, ciorna, coada, model si contabilizare. Stop si inchiderea ferestrei se aplica doar sesiunii respective. Acelasi proiect MBS nu se proceseaza simultan in doua ferestre; agentii unui chat raman mecanismul pentru impartirea acelui proiect.

Limitele serverului sunt distincte de numarul ferestrelor. LM Studio poate procesa cereri in paralel prin continuous batching: metadatele native loaded_instances[].config.parallel descriu configuratia instantei incarcate. Cand sunt mai multe instante si modelul nu identifica una exact, se afiseaza minimul cunoscut numai daca toate instantele declara limita. Aplicatia nu incarca/descarca modele si nu schimba setarea „Max Concurrent Predictions”.
Surse: [parallel requests](https://lmstudio.ai/docs/app/advanced/parallel-requests), [GET models](https://lmstudio.ai/docs/developer/rest/list).

Catalogul si linia de metadate afiseaza cererile simultane declarate sau „necunoscut”. Furnizorii cloud nu publica obligatoriu limita contului prin catalog; HTTP 429 nu demonstreaza o limita numerica si nu face modelul incompatibil.

„Unelte > Alternative furnizori si modele” si cardul dupa HTTP 429 propun selectii salvate compatibile cu profilul. Prioritatea tine cont de alt furnizor, capabilitati declarate, acces testat si preturile declarate. Nu este un clasament al inteligentei si nu garanteaza cota disponibila. Cost zero necesita pret explicit zero pentru intrare si iesire; altfel costul ramane necunoscut. Alegerea doar pregateste selectia si pastreaza ciorna; apesi Trimite explicit, fara retrimitere automata a operatiilor deja executate.

Folderul de lucru se salveaza privat in setari.properties prin alegere, Enter sau iesirea din camp. Valoarea recenta are prioritate la pornire si chat nou; conversatiile reluate isi pastreaza propriul folder. Nu exista cale PRODUCTIE fixa in cod. Salvarile dintre ferestre combina doar preferintele schimbate. Functia de ferestre independente este coordonata in acelasi proces LocalChat; lansarea a doua copii separate prin BAT nu ofera aceasta coordonare.

Catalogul LM Studio pastreaza ID-urile reale ale instantelor incarcate, inclusiv aliasurile personalizate, cu limita fiecareia. Monitorizarea hotfolderului se executa o singura data, din prima fereastra deschisa, pentru Folderul de lucru al acesteia; inchiderea ei transfera monitorizarea urmatoarei ferestre. Celelalte chaturi isi pastreaza propriile foldere de executie.


## Adaugarea unui API si catalogul de modele (1.23.1)
Butonul + de la Furnizor deschide un formular gol: nume, protocol, URL si cheie. Pentru un API OpenAI compatibil alege „Compatibil OpenAI”. Modelele se incarca separat prin „Incarca modele”; configuratia altui API nu este copiata. Meniul ... actualizeaza/redenumeste/sterge furnizorul existent. Modelele introduse explicit raman permise; modelele unui endpoint vechi nu sunt transferate la alt URL.

Daca API-ul nu declara suportul pentru unelte si nu exista modele MBS confirmate, lista nu dispare: modelele de chat neconfirmate pot fi inspectate si testate. Marcajul „MBS neconfirmat” nu garanteaza compatibilitatea. Catalogul poate arata toate intrarile; modelele specializate si cele explicit fara unelte raman delimitate dupa profil. Incarcarea manuala poate rula probe scurte numai daca optiunea de testare este bifata; probele consuma API, iar diagnosticul acestei corectii a folosit numai GET, fara inferenta externa.

Pentru xAI: URL https://api.x.ai/v1, protocol Compatibil OpenAI, cheie de inferenta creata in https://console.x.ai/. API-ul xAI are autentificare Bearer. Cheile Grok/Cursor Agents apartin unui API distinct si nu sunt chei xAI de inferenta. LocalChat explica nepotrivirea, fara sa schimbe automat destinatia si fara sa afiseze cheia in erori.
Surse: [xAI REST](https://docs.x.ai/developers/rest-api-reference/inference), [Cursor APIs](https://cursor.com/docs/api).

Cardurile interactive invalide au o reparare limitata, apoi raspuns in text. Recuperarea foloseste rezultatele deja confirmate si nu executa operatii sau aprobari implicite.

Cardurile de alegere sunt compacte (maximum 720 px), cu optiuni aliniate si derulare pentru continut extins. Alegerea fabricii din card are prioritate pentru ciorna curenta, chiar daca aceasta compara doua fabrici.

Filtrul Arhivate afiseaza numai arhiva. Cand un filtru ascunde toate chaturile, Reseteaza filtrele revine la lista activa, fara modificarea istoricului. Citirile repetitive au o recuperare ghidata limitata, apoi raspuns cu constatari si blocaj fara unelte daca modelul persista.

Hotfolderul actualizeaza chatul existent al aceluiasi folder local, il marcheaza Repornit si pregateste o notificare. Daca chatul este deschis, ciorna noua ramane separat pana la accesare. Nici actualizarea, nici deschiderea nu trimit automat cereri. MSG/EML sunt identificate ca emailuri numai dupa extensie.

Recuperarea dupa repetitii are maximum sase pasi suplimentari. Daca modelul nu produce finalul, apare un mesaj LocalChat cu starea incompleta; coada ramane suspendata. Aceasta protectie nu garanteaza executia corecta a sarcinii de catre orice model.


## Comparare locala de importuri (1.24.0)

**Unelte > Compara local listele de import** ruleaza fara API sau compactarea conversatiei. Alege proiectul, fabrica confirmata, listele XLSX/CSV si optional PDF-urile relevante; poti selecta catalogul XLSX/JSON explicit. Un catalog gol foloseste numai snapshotul privat al fabricii alese din pdfcontrol/data_lokaal, fara substituirea altei fabrici. Nu deduce fabrica din litera discului.

In chat, MBS are aceeasi unealta `pdfcontrol_compare_import(project, factory, imports, drawings?, catalogue?)`, cu orice model compatibil cu unelte. Modelul trebuie sa aleaga unealta; citirea/interpretarea finala de catre AI poate consuma tokeni, dar compararea locala nu face inferente. Modul Normal ramane fara unelte sau instructiuni MBS.

Motorul din integration/import_audit.py este distribuit ca pdfcontrol/import_audit.py. Citeste originalele fara modificari; scrie numai rapoarte locale in analyses/imports/<hash>/report.json si report.html. Cache-ul include hashurile surselor si motorului. Rezultatul in chat este limitat la numaratori, cateva exemple si caile rapoartelor; citeste doar fragmentele necesare, fara retrimiterea cataloagelor/tabelelor intregi. Din terminal: Python-ul portabil cu `-I pdfcontrol/import_audit.py --request cerere.json --output folder_local`; cererea contine project, factory, imports, drawings si catalogue.

Verificarile sunt conservatoare: separa codurile MBS de MB, pastreaza formulele neverificate ca atare, numele de baza nu dovedesc echivalenta fizica, unitatile lipsa din catalog raman neconfirmate, iar Lengte se cere pentru articole in metri. Tabelele PDF folosesc extractorul propriu PDFCONTROL cu marca/pagina/pozitie; un PDF scanat sau tabel nerecunoscut cere OCR/verificare, nu devine articol absent. Cotele geometrice izolate nu sunt transformate automat in lungimi; candidatii expliciti din tabel raman de verificat. Nu modifica XLSX, nu importa in ISAH si nu copiaza pe server. Instrumentul nu inlocuieste controlul structural sau aprobarea desenelor.

Compararea directa locala ocoleste compactarea si API-ul. Un context mai mare nu elimina un HTTP 504; limita necesara depinde de fragment, rezumat, instructiuni, rezerva de iesire si tokenizarea modelului. Durata compactarii este cea din sectiunea 1.25.2.


## Import permanent de cataloage (1.24.1)

Deschide **Unelte > Cataloage fabrici**, selecteaza fabrica (Soest, Alphen, Veenoord sau Lelystad), apoi lista XLSX descarcata si **Compara lista**. Verifica denumirile/datele noi, modificate si absente, confirma explicit ca fisierul apartine fabricii selectate si apasa **Importa si activeaza**. Codurile absente necesita si confirmarea ca lista noua este completa; nu sunt stergeri presupuse. Lipsa catalogului Lelystad nu blocheaza primul import si nu foloseste catalogul altei fabrici. Nu este necesar API, model sau compactarea chatului.

Catalogul activ este `pdfcontrol/data_lokaal/catalogus_FABRICA.json`; originalul XLSX, versiunea precedenta si diferentele sunt arhivate in `pdfcontrol/data_lokaal/catalogue_sources/FABRICA/`. Registrul este `catalogues_registry.json`. Fereastra arata numarul de articole, data ultimei activari (daca exista) si sursa la trecerea mouse-ului peste informatia catalogului. Comparatia temporara din **Compara local listele de import** ramane distincta de activarea permanenta.

Sursa XLSX trebuie sa aiba tabelul Artikel/Omschrijving recunoscut; unitatile/statusurile disponibile sunt pastrate. Randurile excluse, codurile MBS conflictuale sau lipsa articolelor MBS blocheaza activarea. Lipsa unei unitati explicite este semnalata si nu autorizeaza presupuneri. Confirmarea fabricii este a utilizatorului; denumirea fisierului nu dovedeste fabrica. Instrumentul nu corecteaza documentele proiectelor si nu importa in ISAH.

Daca sursa/catalogul se schimba intre comparare si import, compara din nou. Importurile folosesc o blocare comuna pentru registru si restaureaza snapshotul/registrul la erori de activare. Buildurile noi nu mai suprascriu datele `data_lokaal` ale instalarii: catalogul runtime importat de utilizator este autoritar; sunt initializate numai fabricile care lipsesc si au o sursa in pachet. Nu este necesara copierea catalogului utilizatorului inapoi in sursele de build. Cataloagele, registrele si arhivele raman private, in afara Git.

## Reluarea compactarii (1.24.2)

Pragul procentual declanseaza compactarea, nu stabileste durata API. Limita de context trebuie sa fie cunoscuta; nu exista un context minim universal care garanteaza raspunsul unui furnizor.
Compactarea foloseste fragmente limitate dupa context, rezumatul anterior si spatiul de raspuns. Fiecare rezumat reusit are un checkpoint privat in `compaction-cache/`, separat per chat si profil. Reluarea explicita poate reutiliza fragmente identice dupa un timeout, inclusiv dupa repornirea aplicatiei. Schimbarea modelului, endpointului, instructiunilor sau datelor invalideaza rezultatele respective. Datele nu sunt publicate in Git; directoarele pastreaza cel mult 128 de rezultate timp de maximum 30 de zile. Directorul poate fi sters cu aplicatia inchisa daca nu doresti sa pastrezi rezultatele intermediare.
Un checkpoint nu este memorie activa si nu autorizeaza executii. Numai compactarea completa si valida inlocuieste contextul activ; istoricul original ramane integral. La Stop sau esec, ciorna este pastrata si nu se trimite automat. Furnizorul poate continua sa raspunda lent sau cu HTTP 504; comparatia locala a importurilor ramane disponibila fara model.

## Agenti automati si propuneri in chat (1.25.0)

In MBS, **Unelte > Agenti automati pentru verificari independente** este activ implicit. Aplicatia recunoaste cereri curente care combina verificarea surselor/emailurilor, listelor de import/catalogului si rapoartelor/desenelor. Cand exista cel putin doua categorii independente, porneste direct doua sau trei sarcini, fara sa depinda de o chemare run_agents inventata de model. Un mesaj lung despre o singura operatie, o intrebare generala, textul citat si cererea „fara agenti” nu declanseaza acest flux. Aceasta este o clasificare locala limitata, nu un planificator universal. Functioneaza cu modelul/furnizorul selectat compatibil cu protocolul aplicatiei, inclusiv servere locale; limitele API sau resursele locale pot produce rezultate partiale. Nu exista o lista speciala MiniMax/Qwen.

Cel mult doua sarcini ruleaza simultan (una pe servere custom din 1.28.7, vezi `agents.parallelism`), trei per grup, cu continuare automata si protectie la bucle. Iesirea urmeaza profilul de raspuns selectat si spatiul ramas in context. Durata este cea a cererilor catre furnizor, cu Stop si protectiile conexiunii. Agentii automati au doar citiri si, daca modul parinte permite, raportul privat al comparatiei locale de import. Nu ruleaza comenzi terminal, nu modifica/copiaza fisiere de proiect si nu relanseaza PDFCONTROL. Coordonatorul foloseste constatarile si executa doar actiunile autorizate ramase. Delegarea explicita ramane disponibila. Panoul se deschide pentru sarcini efective, iconita pulseaza si consumul tuturor cererilor este contabilizat. Oprirea anuleaza intregul grup. Citirea unui chat nu porneste agenti.

Sugestiile sunt legaturi text compacte in aceeasi zona derulabila cu raspunsurile, fara bifare. Cand urmaresti finalul discutiei, noul card este adus in vedere; cand citesti mesaje vechi, pozitia de lectura ramane intacta. Click sau Tab pregateste numai un draft, care ramane editabil; nu trimite si nu executa. Intrebarile necesare au optiuni text, camp liber si trimitere explicita. Poti raspunde direct si din editor. Propunerile nu se reconstruiesc din orice intrebare gasita in textul istoricului. Confirmarile de unelte sunt punctuale in chat; Detalii extinde textul comenzii, iar inchiderea sau Stop inseamna refuz. Un raspuns liber la confirmarea unei unelte nu este un „da”: devine draft pentru clarificare, fara executie automata.

Fabrica/locatia confirmate sunt salvate per chat, separat de memoria compactata. O comparatie cu numele altei fabrici nu schimba selectia. Reteaua deconectata nu sterge alegerea; nu reprezinta nici confirmarea ca destinatia este accesibila. Cere explicit „proceseaza proiectul ... la MBS ...” sau schimbarea fabricii cand doresti alt scop.

## Transport compactare (1.25.1)
Politica de durata din aceasta sectiune este inlocuita de 1.25.2. Streaming-ul, acceptarea JSON complet si pastrarea arhivei la timeout raman.
Compactarea cere streaming pentru a primi progresul furnizorului in loc sa astepte intregul raspuns JSON. Progresul nu este publicat ca memorie si nu autorizeaza actiuni. Raspunsurile JSON sunt acceptate in continuare. Limita de inactivitate ramane 120 secunde; bugetul total este max(5 minute, 2 minute x numar fragmente), plafonat la 15 minute si comun reincercarilor. Nu se reia inferenta automat dupa timeout. Progresul continuu nu poate prelungi cererea peste bugetul total. Aceasta reduce expirarea prematura a planurilor cu multe fragmente, fara garantie asupra vitezei sau disponibilitatii API.

## Compactare fara plafon artificial (1.25.2)
Aceasta versiune inlocuieste politica de asteptare 1.25.1: compactarea nu mai are termen total fix de 5–15 minute si nu mai trimite limita mica max_tokens derivata din lungimea memoriei pentru API compatibile OpenAI. Serverul/modelul decide capacitatea de generare; Anthropic necesita max_tokens si pastreaza valoarea implicita a protocolului. Limita contextului si marja de siguranta raman respectate, iar memoria finala ramane concisa. Stop ramane disponibil; o conexiune fara date timp de 10 minute poate expira.
Finalizarile length/max_tokens nu sunt rezumate complete. Sunt refuzate si nu se salveaza in cache. Vechile checkpointuri nevalidate nu se reutilizeaza; fisierele si istoricul integral raman pastrate. Acest lucru nu poate elimina indisponibilitatea serverului ori limita de iesire configurata chiar pe server.

## Pregatirea locala a cantitatilor FAST (1.26.0)
Din chat MBS poti cere pregatirea unei copii FAST; modelul are unealta `pdfcontrol_prepare_fast_import`. Fara model sau compactare: **Unelte > Pregateste import FAST**, alege proiectul, fabrica confirmata, XLSX sursa si un nume nou de iesire in folderul de lucru. Se aplica numai regulile deja confirmate din fisierul privat `fast-import-rules.json`; lipsa unei reguli nu autorizeaza conversii.
Pentru regula PIR confirmata, suprafata pe bucata se calculeaza din latime si lungime in mm, apoi se reprezinta in Lengte FAST prin x1000. Fractia strict peste .5 se rotunjeste in sus; exact .5 si sub in jos. Aantal si dimensiunile originale raman neschimbate. Auditul separat pastreaza precizia exacta si diferenta de rotunjire. Nu modifica unitatea catalogului.
Sursa si fisierele existente nu sunt suprascrise. Verifica copia/auditul in FAST inainte de sincronizarea autorizata folosind mecanismul obisnuit de copiere si arhivare. Toolul nu importa in ISAH/FAST si nu transfera pe retea. Regula si sursele reale sunt private, excluse din Git.

### Imagini atasate (1.26.0)

Lipirea unei capturi sau atasarea unui PNG/JPEG/GIF static trimite continutul vizual la apasarea Trimite, catre furnizorul selectat. Sunt necesare un model si o ruta API cu suport vizual; capabilitatile necunoscute nu sunt presupuse negative. In Normal imaginile nu activeaza uneltele MBS; in MBS modelul poate analiza captura si continua cu uneltele permise. Selectia unui folder nu incarca automat imaginile din el.

Din 1.28.2, imaginile sunt retrimise doar in mesajul curent: in mesajele anterioare modelul vede un marcaj text in locul imaginii (cererile raman mici). Daca are nevoie din nou de o imagine, atasati-o din nou.

Maximum 4 imagini/mesaj, 5 MiB/imagine si 16 megapixeli. Copiile originale cu hash se pastreaza privat in `atasamente_imagini`; JSON-ul conversatiei retine doar referintele. Acest director trebuie inclus la mutarea completa a datelor aplicatiei. Exportul JSON singur nu include pixelii. Vechile mesaje cu simple cai locale necesita reatasarea imaginii. Contextul vizual este estimat (~4096 tokeni/imagine), nu consum facturat. Modelul poate interpreta gresit o imagine; verificarile FAST raman deterministe in unealta locala.

Protocol: [OpenAI image input](https://developers.openai.com/api/docs/guides/images-vision), [Anthropic image blocks](https://platform.claude.com/docs/en/build-with-claude/vision). Nu sunt create incarcari separate sau trimiteri catre alt furnizor.

### Manual aliniat (1.26.2)

Sectiunile de utilizare pentru agenti descriu limitele curente: 3 sarcini, 2 simultane, 16 pasi, iesire dupa profilul selectat si durata data de furnizor. Compactarea urmeaza sectiunea 1.25.2. CHANGELOG pastreaza formularea din versiunea in care fiecare limita a fost introdusa.

### Stabilitate si probleme cunoscute (1.26.1)

Vezi [raportul de dezvoltare](DEVELOPMENT_STATUS.md) pentru istoricul functional, cauzele confirmate si problemele ramase. Hotfolderul foloseste `hotfolder-generated.json` privat pentru rezultatele identificate ale uneltelor; nu exclude global folderele cu desene sau liste. Editarea ulterioara a unui rezultat de catre utilizator poate genera din nou o notificare. Destinatiile shell calculate dinamic fara identificare certa raman monitorizate, pentru a nu ascunde surse legitime.

Grupurile de agenti nu mai au o limita comuna de trei minute. Stop si protectiile conexiunii raman disponibile; panoul arata asteptarea API si compactarea. Mai mult timp nu garanteaza un raspuns corect sau disponibilitatea furnizorului.

## Prefix stabil si masurarea cererii (1.27.0)

- Promptul de sistem nu se schimba de la un mesaj la altul, deci LM Studio poate refolosi cache-ul KV al istoricului. Indexul de progres si memoriile confirmate se trimit intr-un singur bloc scurt dupa ultimul mesaj, numai in MBS. In Normal nu exista unelte, reguli MBS sau memorii.
- Regula limbii de raspuns apare o singura data. Limba interfetei ramane separata si nu se trimite modelului.
- Fereastra de context are patru randuri: Prompt de sistem, Definitii unelte, Conversatie si Rezultate unelte. Valorile cu ~ sunt estimari, nu masuratori ale furnizorului.
- Pentru modelele cu reasoning, linia de utilizare afiseaza Gandire: N cand API-ul raporteaza reasoning_tokens. Textul de gandire nu este salvat si nu este retrimis.

## Selectia uneltelor si overhead redus (1.27.1)

- In MBS, promptul de sistem este mai scurt (~4,8k caractere), iar regulile PDFCONTROL stau in skill-ul pdfcontrol si in descrierile uneltelor. Cererea de proba scade de la 28348 la 10891 caractere in modul doar citire (~-62%); valorile cu ~ sunt estimari.
- Uneltele care scriu sau ruleaza comenzi (write_file, edit_file, copy_path, move_path, run_command, save_rule etc.) sunt trimise modelului numai cand cererea le cere (cuvinte-cheie in cele sase limbi sau apeluri anterioare); modelul poate cere localchat_enable_tools. Permisiunile raman aceleasi, iar modul doar citire nu poate fi deblocat.
- Optiunea de meniu Unelte > Trimite toate uneltele (fara selectie dupa relevanta) trimite lista completa, ca in versiunile anterioare. Se salveaza in setari ca tools.all.
- pdfcontrol_live_status nu mai apare in lista modelului; apelurile salvate in conversatii vechi functioneaza in continuare.

## Context sub control (1.27.2)

- Rezultatele vechi ale uneltelor sunt reduse in cerere (nu in arhiva, export sau ecran): ultimele 6 raman intregi, iar cele vechi pastreaza unealta, argumentele, caile, identificatorii, status, delivery_verified, job_id si erorile, cu indicatia de a reapela unealta (offset/limit). Meniul Unelte > "Reduce rezultatele vechi ale uneltelor in cerere" (context.reduceOld, implicit pornit).
- Plafonul per rezultat este 16000 de caractere (MCP 24000), cu paginare: list_dir, find_files, search_text si read_file continua cu offset=N; citirea PDF se opreste la limita paginii.
- Compactarea automata este pornita implicit pentru chaturile noi; chaturile existente si valoarea salvata explicit in setari se pastreaza. Cu compactarea oprita, la ~80% din limita apare un avertisment (/autocompact on sau /compact).
- Pe o bucla sintetica de 40 de rezultate, cererea scade de la ~297k la ~29k tokeni estimati (~-90%).

## Unelte PDFCONTROL de citire (1.28.0)

- `pdfcontrol_job_summary(project, job_id)`: stare, delivery_verified, cai raport/livrare si numaratori (desene, constatari, per status si severitate, coduri frecvente, silent_checks) dintr-un job real. `pdfcontrol_job_findings(project, job_id, offset, filter, max_chars)`: constatari paginate (next_offset), filtrate pe cuvinte. `pdfcontrol_list_projects(offset)`: proiectele, 50 pe pagina. `pdfcontrol_catalogue_status(factory, project?, article?)`: catalogul activ, regulile FAST si cautarea unui articol; fabrica ramane cea confirmata, niciodata dedusa.
- Toate sunt numai citire: merg in modul read-only si in agentii de analiza, nu pornesc joburi si nu inlocuiesc rapoartele PDF.
- `pdfcontrol_status` nu mai arata modelului PID-uri sau trasee; diagnosticul complet ramane local (pdfcontrol/runtime/octop_status_diagnostic.json si `octop_mcp.py --self-test`).
- Skill-ul `productie-projecten` (1.28.1) este instalat doar local: sursa in `packaging\skills\productie-projecten\` (ignorat de git, contine date de productie), instalat de Build.ps1 in `skills\productie-projecten\`. Descrierea YAML pe mai multe randuri este acum citita complet.

## Gandire si trunchiere (1.27.3)

- Bara de stare arata "Modelul gandeste: ~N tokeni de ratiocinare" cat timp modelul gandeste in streaming; gandirea nu apare ca raspuns, nu se salveaza si nu se retrimite. Streamingul ramane implicit, deci conexiunea nu ramane tacuta ~100 s (HTTP 524).
- Setari rapide, Gandire: Automata sau Oprita (reasoning_effort=none), numai pentru API custom compatibil OpenAI. Din 1.28.8 aplicatia decide per model: pe custom gandirea este oprita implicit DOAR cand se stie ca modelul gandeste si ca oprirea functioneaza; in rest ramane Automata si nu se trimite nimic. Se stie din metadate (OpenRouter, LM Studio), din reguli de nume pentru furnizorii verificati (Mistral, NVIDIA, gonkarouter) sau dintr-un test scurt in fundal la alegerea modelului (doua cereri mici, rezultatul se salveaza per model). Cand oprirea implicita se aplica, vezi o singura data in bara de stare ca gandirea este oprita pentru raspunsuri mai rapide si ca o pornesti din Setari rapide > Gandire. Acelasi meniu arata starea detectata si un element "Testeaza gandirea" care repeta testul. Alegerea ta explicita (Automata sau Oprita) se salveaza si castiga mereu; un model care nu poate fi oprit nu primeste niciodata parametru. Motivul: o faza lunga de gandire fara octeti depaseste ~100 s la proxy (HTTP 524). Furnizorii non-custom nu se schimba. Verificat pe serverul real: oprita = ~1 s si 0 tokeni, fata de ~50-80 s si ~1,6k-2,7k tokeni; celelalte parametri incercati sunt ignorati de server si nu sunt oferiti.
- Din 1.28.10: compactarea trimite o limita de iesire explicita si reincearca de cel mult 2 ori cand raspunsul este taiat (limita mai mare, apoi fragmente mai mici fara gandire, cu reluare din checkpoint); daca tot esueaza, mesajul spune ca gandirea modelului a consumat limita de iesire si arata tokenii de gandire si motivul oprit, iar istoricul ramane neatins. Bara de stare arata de ce a pornit compactarea (de ex. "estimare ~72% dupa rezultatele noi").
- Din 1.28.11: modelul scrie scripturile si fisierele temporare intr-un folder scratch al conversatiei (`%TEMP%\LocalChat\<conversatie>`, nu in proiect si nu pe server). LocalChat refuza fisiere ajutatoare noi (`.py`, `.ps1`, `.bat`, `.md`, `_*`, `tmp*` etc.) in folderul proiectului si pe retea, chiar si in "Permite tot"; ce se scrie sau se modifica pe server cere mereu o confirmare cu lista de fisiere (si "Da mereu" nu o ocoleste), iar pe server pot ajunge doar pdf, xlsx, xls, csv, dwg, dxf, ifc, docx si zip. Comenzile `run_command` si scripturile care ating o cale de server sunt analizate euristic si cer aceeasi confirmare. Uneltele `list_stray_files` si `cleanup_stray_files` arata si sterg (numai dupa confirmare) fisierele ajutatoare ramase.
- Din 1.28.12: cand conversatia devine prea mare (contextul depaseste limita si compactarea nu il poate reduce) sau compactarea esueaza dupa reincercari, LocalChat continua singur intr-o conversatie noua, pentru acelasi proiect, folder, provider si model. Predarea se construieste fara model (proiect, foldere, regulile dure, ce s-a facut, fisierele citite/scrise, confirmarile tale, ultimele mesaje, memoria de compactare daca exista); conversatia veche se arhiveaza (nu se sterge), iar sus apar legaturi: "Continuare din: <titlu>" in cea noua si "Continuat in: <titlu>" in cea veche. Daca rula o cerere, ultimul tau mesaj se retrimite automat in conversatia noua. Poti face acelasi lucru oricand cu butonul "Continua intr-o conversatie noua" sau cu `/continue`. Daca o conversatie creata astfel depaseste imediat limita, LocalChat arata eroarea in loc sa continue la nesfarsit; alege atunci un model cu context mai mare.
- Din 1.28.13: unealta `pdfcontrol_fix_missing_pairs` completeaza plasele pereche lipsa ale unui proiect de productie: pentru fiecare desen V fara pereche W citeste numarul plasei scris pe desen, il cauta in folderul proiectului (desene finale/separate) si il copiaza sub numele perechii lipsa (`<proiect>_<marca>_W.pdf`), fara sa suprascrie ceva si fara sa modifice sursa; raporteaza copiat / negasit / ambiguu / neatins. Modelul o foloseste inainte de orice script. Copierea pe server si scrierea fisierelor noi de productie nu mai cer confirmare; suprascrierea sau modificarea pe loc a unui fisier existent de pe server, mutarea si stergerea cer in continuare confirmare, iar scripturile, `.md`, `_*` si `tmp*` raman refuzate pe server si in proiect. Tot din 1.28.13: `pdfcontrol_compare_server_revisions` (doar citire; `integration/compare_server_revisions.py`) compara folderul proiectului de pe server cu cel descarcat dupa numarul desenului si revizie (camp Rev din cartus, altfel sufix `_rev`; ordinea este euristica) si nu scrie nimic; promptul ruteaza controlul planselor la `pdfcontrol_start_check` (+ `job_summary`/`job_findings`), compararea vechi/nou la `pdfcontrol_start_compare` si revizia server/descarcat la unealta noua, fara PowerShell/Python/OCR; `PdfAutoFill` completeaza proiectul (din folderul de lucru) si PDF-urile (toate originalele; OUD/NIEUW la comparare) cand modelul le omite.
- Din 1.28.14: dialogul PDFCONTROL (Unelte > "PDFCONTROL: operatii directe...", butonul PDFCONTROL din bara de compunere sau `/pdfcontrol`) lucreaza acum de sine statator: se deschide fara conversatie si fara folder de lucru; proiectul se alege dintr-o lista cu folderele de 6 cifre din Downloads\PRODUCTIE (completat automat din conversatia curenta, daca exista), PDF-urile proiectului se aleg automat (`PdfAutoFill`, selectia manuala ramane posibila), iar fiecare actiune (Verifica desenele, Extrage planse si perechi, Completeaza perechi V/W cu `pdfcontrol_fix_missing_pairs` la nivel de proiect, Compara OUD/NIEUW cu OUD/NIEUW implicit, Flux complet, Regenereaza raportul PDF, plus Compara cu serverul prin `pdfcontrol_compare_server_revisions`) ruleaza cap-coada cu mesaje clare in loc de esec tacut; `Deschide raportul` deschide rezultatul; rezultatele joburilor raman in `Controle/Octop-PDFCONTROL`, perechile completate se copiaza langa desenul V, nimic nu se scrie in radacina proiectului din hotfolder in alta forma; modul doar-citire permite numai compararea cu serverul. Teste: `Release11214Test` (816 verificari, actiunile rulate pe un proiect sintetic).
- Comenzi sensibile (din 1.28.9): comenzile (si scripturile rulate dupa cale, inclusiv `-EncodedCommand`) care monteaza/demonteaza unitati de retea (`net use`, `New-PSDrive -Persist/-Credential`, `subst` pe UNC), folosesc credentiale (`Get-Credential`, `cmdkey`, `runas`, SecureString, DPAPI) sau citesc cookie-uri/parole de browser (`Cookies`, `Login Data`, `Local State`, `cookies.sqlite`) cer MEREU confirmare, chiar si cand aprobarile sunt pe automat. Cardul spune ce face comanda si de ce e sensibila (6 limbi) si ofera Permite / Permite mereu pentru aceasta tinta / Refuza. "Mereu" se retine per categorie si tinta (alt server, alt profil de browser sau alta categorie intreaba din nou) si se salveaza in setari fara secrete. In setarile rapide: "Comenzi sensibile: retine alegerile" (debifat = intreaba mereu) si "Sterge aprobarile sensibile retinute". Refuzul spune modelului sa nu repete si sa nu ocoleasca.
- Din 1.28.9: la HTTP 429/503 LocalChat spune explicit ca furnizorul este saturat (nu contextul), conduce cu reincercarea si ofera alt model doar optional; 429 se reincearca automat de cel mult trei ori, inainte de orice raspuns. La >= pragul de context compacteaza singur. Dupa reincarcarea modelelor, conversatia curenta ramane si procentul de context o include (spus in bara de stare).
- Din 1.28.9: unealta `download_url` descarca fisiere de la link-uri directe (despacheteaza safelinks Outlook, limita de dimensiune, SHA-256, numai in folderul de lucru, cu aprobare); linkurile WeTransfer se deschid in browser (LocalChat nu apeleaza API-uri private). Apelurile de unelte scrise de model ca text nu se executa niciodata si raspunsul care le urmeaza este marcat NEVERIFICAT. Fisierele ajutatoare scrise de agent in folderul proiectului (nume cu `_`, `Bronnen_`, `temp_`/`tmp_`, fisiere `.tmp`/`.part`, scripturi) nu mai genereaza notificari de hotfolder, iar `run_command` nu mai face inventarul folderului. Prompt-ul agentului cere raspunsuri de expert: intai uneltele/fisierele, o singura intrebare precisa doar daca lipsesc detalii importante, apoi raspuns structurat cu exemple si recomandari.
- Daca un server respinge parametrul (400/422), cererea se reia o singura data fara el si respingerea se tine minte pentru acel url si model.
- Rezerva adaptiva (~1,25 x gandirea observata, plafon 8192) in max_tokens; mesaj clar cand gandirea a consumat toata limita; raspunsurile trunchiate nu ruleaza unelte; reincercari numai la 502/503/504 si, din 1.28.7, la 522/523/524 (proxy, inainte de orice raspuns; max 3 incercari, pauza ~4 s x incercare). Compactarea (automata si /compact) cere gandire oprita pe custom si lucreaza pe fragmente de ~8000 tokeni; eroarea 524 este afisata ca `HTTP 524 (proxy timeout ~100 s)` cu sfat exact.
## Cont ChatGPT (1.29.0)
Alege **ChatGPT (cont)** la Furnizor, apasa **Continua cu ChatGPT**, apoi autentifica-te si autorizeaza LocalChat in browser. Selecteaza un model din catalogul contului. Nu introduce parola sau tokeni in campul de cheie API. Conturile se salveaza separat ca furnizori; fiecare conversatie pastreaza profilul sau. Deconectarea incearca revocarea sesiunii si anunta daca revocarea nu a putut fi confirmata.
Cereri eligibile din plan, limite si credite: verifica setarile de utilizare din ChatGPT. Nu este garantat accesul la toate modelele afisate pe site, nu sunt importate conversatiile ChatGPT si nu se foloseste automat o cheie API platita.
Acreditarile private sunt in `~/.localchat-chatgpt`, in afara distributiei si a conversatiilor. Nu include folderul in exporturi sau in suport.
Surse oficiale: https://developers.openai.com/siwc/token-sharing-open-source/sign-in si https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference .

### Cont ChatGPT prin Codex local (1.30.0)
Selecteaza **Codex (cont ChatGPT)** la Furnizor, apoi **Foloseste sesiunea Codex**. Codex trebuie instalat si conectat cu ChatGPT pe acelasi calculator. Acest buton verifica sesiunea existenta si incarca modelele; nu deschide SIWC in browser si nu foloseste o cheie API de rezerva. Selecteaza apoi modelul returnat de catalog. Daca nu esti conectat, autentifica-te in aplicatia Codex sau extensia/CLI oficiala si reincearca.

LocalChat lanseaza propriul `codex app-server --stdio` (identitate localchat), cu thread efemer per tura. Istoricul ramane la LocalChat; tokenurile raman gestionate de Codex. Uneltele MBS sunt executate local prin aprobarile LocalChat. Normal nu injecteaza unelte/reguli MBS, dar Codex isi poate aplica instructiunile globale si politicile workspace-ului. Stop opreste numai procesul propriu, nu deconecteaza extensia VS Code. Furnizorul vechi ChatGPT (cont) este SIWC si ramane separat; eroarea de acces delegat nu este declarata rezolvata de aceasta implementare.

Sursa protocolului: https://learn.chatgpt.com/docs/app-server . `dynamicTools` este experimental, verificat cu codex-cli 0.160.1. Restrictiile abonamentului si ale workspace-ului Codex raman aplicabile. Selectarea/incarcarea modelelor nu genereaza inferente. Testele manuale din catalog consuma utilizarea contului; nu includ documente sau chatul curent.

Pentru furnizorul Codex, profilurile de iesire si controlul gandirii din rutele HTTP nu sunt inca mapate pe parametri nativi; se aplica setarile Codex. Nu se promite o limita exacta de iesire din selectorul HTTP.

### Context si selectie Codex (1.30.1)
Modelele de chat Codex sunt selectabile in MBS si Normal, inclusiv din catalogul salvat de 1.30.0. Coloana de context documentat foloseste catalogul local nativ Codex (models_cache.json), cu model exact si data de actualizare verificata; fisierul nu este copiat in distributie. Contextul declarat si fereastra efectiva sunt valori distincte: fereastra efectiva apare numai dupa notificarea nativa de utilizare dintr-o tura reala. Incarcarea/verificarea metadatelor nu genereaza inferenta. Metadatele lipsa, corupte sau mai vechi de 7 zile raman necunoscute. Nu se deduce contextul din numele modelului si nu se copiaza credentiale Codex.

### Permisiuni Codex si API (1.30.2)
MBS foloseste permisiunile selectate in LocalChat; ASK si AUTO permit solicitarea operatiilor, iar Tools/FileGuard decid executia si aprobarile. Codex primeste workspace-write numai pentru propriul scratch intern, nu acces nativ de scriere in proiect. Scrierea reala in proiect ramane in uneltele LocalChat. Normal si analiza raman readonly. Un acord scris in chat nu modifica selectorul Doar citire. Rutele API compatibile nu primesc un sandbox Codex; starea reala a hostului este transmisa separat fiecarui agent.
### Import local din desene (1.31.0)
`pdfcontrol_drawing_import` extrage local tabelele PDF/OCR, coreleaza V/W fara dublarea pozitiilor, verifica denumirile in catalogul fabricii confirmate si poate genera o copie XLSX dupa coloanele unui sablon existent. Pastreaza auditul pe pagina/pozitie, reciteste celulele scrise si reutilizeaza loturile nemodificate. Nu necesita un model diferit: este o unealta comuna profilului MBS. Pentru folosire si limite consulta [fluxul documentat](integration/DRAWING_IMPORT.md).
Rezultatul ramane CONCEPT: cotele trebuie sa fie etichetate explicit; m3 este preluat cand este tiparit sau calculat local din corpuri/goluri cu provenienta; geometria propusa nu este validata doar prin aritmetica. OCR-ul neclar si variantele fizice necesita interpretare. Fabrica, Hoofdregel, Mengsel si Fase se reiau din deciziile proiectului; nu se inventeaza si nu se cer repetat daca sunt deja confirmate. Nu modifica sursele si nu transfera pe server/ISAH.
Rezultatele native Codex sunt retinute separat inainte de compactarea contextului activ, apoi returnate exact o singura data. Compactarea nu mai ascunde rezultatul pentru RPC si nu se reexecuta operatiile pentru a-l reconstrui.

### Citirea vizuala a PDF-urilor si fluxul de proiect
`pdfcontrol_read_page` poate reda o pagina sau un crop, cu text/OCR local. Trimiterea imaginii la model este implicit oprita; activati numai cu acordul utilizatorului din Unelte > Trimite paginile PDF cerute catre modelul selectat. Este necesar si suport vizual confirmat; un model doar text primeste text/OCR, fara pretentie de inspectie vizuala. Alegerea furnizorului din chat determina destinatia. Imaginile pot contine date ale proiectului. Dezactivarea opreste atasarea imaginilor la tura urmatoare; o cerere deja pornita trebuie oprita cu Stop. Citirea vizuala nu este aprobare tehnica si nu inlocuieste controalele motorului. Vezi [fluxul operational](integration/LOCALCHAT_WORKFLOW.md) si [importul din desene](integration/DRAWING_IMPORT.md).

### Invatarea regulilor din documente
In MBS, poti cere invata din acest fisier si memoreaza. Modelul citeste sursa si formuleaza o regula concreta; aplicatia o afiseaza impreuna cu domeniul General/Proiect intr-un card de confirmare. Numai Permite salveaza regula propusa; Permite tot nu aproba propuneri viitoare. Refuza sau Stop pastreaza memoria existenta. Nu se memoreaza intreaga comanda de invatare si nu se transforma automat continutul documentelor in instructiuni. Regulile exacte declarate direct raman disponibile, iar Normal nu foloseste memoria persistenta. Memoriile se inspecteaza/editeaza din Unelte > Memorii locale.

## Rationament si dezvoltare automata (1.33.0)
In MBS, modelul poate completa procedurile prin rationament general, citire vizuala si cititoare/calculatoare locale adaptate. Un extractor incomplet nu justifica oprirea la un XLSX gol. Rezultatul completeness al importului arata valorile obligatorii lipsa, separat de aprobarea tehnica.

Unelte > Dezvoltare automata LocalChat activeaza localchat_develop si selecteaza folderul surselor Git. Sursa trebuie sa fie curata si sa aiba origin-ul personal configurat. Modelul poate incepe o copie Git separata, inspecta si modifica surse (inclusiv editarea unui fragment exact, fara retrimiterea fisierului mare), adauga regresii, actualiza versiunea si documentatia, apoi cere validate si publish. Gazda executa buildul si testele, reciteste versiunea JAR si permite publicarea doar pentru rezultatul exact verificat, pe o ramura proprie. status ofera jurnalul erorilor; un push esuat poate fi reluat pe acelasi commit.

Functia este implicit oprita. Testele executa cod local cu drepturile utilizatorului, nu intr-un sandbox de sistem. Normal, modul doar citire si agentii de analiza nu primesc aceasta unealta. Setarile, cataloagele si proiectele raman in afara surselor editabile. Instalarea buildului pregatit se face separat, cu backup si aplicatia inchisa; nu este o inlocuire automata a programului care ruleaza. Calitatea rezultatului depinde si de modelul ales.


## Lange controles afronden - 1.33.9

Een lange hoofdopdracht stopt niet meer uitsluitend omdat 80 modelstappen zijn bereikt. Dit is nu een voortgangscontrole: nieuwe succesvolle bronlezingen of handelingen laten dezelfde beurt automatisch doorgaan, met behoud van uitgevoerde operaties en resultaten. Een nieuw bericht met "continua" is daarvoor niet nodig. Inventarissen, polling, fouten en identieke handelingen verlengen de beurt niet.

Zonder nieuwe voortgang volgt een eindantwoord zonder operationele tools. Expliciet begrensde hulpagents houden hun limiet en reserveren de laatste aanvraag voor de afsluiting. Een onbruikbaar antwoord krijgt een zichtbare lokale melding en blijft gedeeltelijk werk; onbekende maten of niet-uitgevoerde handelingen worden geen goedkeuringen. Stop en de bestaande machtigingen blijven actief.

## Volledige tekenbladen in rapporten

Controle- en vergelijkingsrapporten behouden het volledige bronblad, inclusief renvooi en titelblok. Kleine bijschriften staan buiten het tekengebied; volledige bevindingen blijven in het rapport. Voor een beoordeling vanuit de chat gebruikt de PDFCONTROL-skill `pdfcontrol_review_report(project, files, findings)`, met projectrelatieve bronbestanden en Nederlandstalige bevindingen. Dit maakt een nieuw lokaal rapport zonder technische goedkeuring. Historische rapporten worden niet automatisch herschreven.

WeTransfer-downloadvoorwaarden: toon altijd een afzonderlijke bevestiging, ook bij automatisch toegestane bestandsacties. Zonder expliciete instemming wordt niets geaccepteerd. De keuze geldt alleen voor de huidige download en heeft geen permanente toelating.

### Onterechte connectorblokkade en broninventaris

De aangeleverde conversatie bevat succesvolle lokale toolresultaten, gevolgd door de modelclaim dat niets terugkwam. Een echte Codex-proef met hetzelfde model bevestigde drie onafhankelijke bewijswaarden, inclusief een hostbewerking van 16 seconden; daarmee is geen permanente verbindingsstoring bewezen. De agent corrigeert zo'n ongefundeerde eindmelding maximaal eenmaal op basis van de recent werkelijk geleverde resultaten. Hij herhaalt geen bestandenhandeling, omzeilt geen fout/toestemming/Stop en markeert een herhaalde onbruikbare eindmelding als gedeeltelijk. De volledige oorspronkelijke antwoorden en resultaten blijven in de chat bewaard.

pdfcontrol_project_files slaat standaard de bekende gegenereerde engine-/controle-/rapportmappen over. Echte bronnen in onbekende mappen blijven zichtbaar, evenals bijlagen onder Controle. include_generated=true geeft het complete auditinventaris terug; de omvang en uitsluitingen staan expliciet in de uitvoer. Dit is een inventariswijziging in de LocalChat-MCP-adapter, geen nieuwe technische acceptatieregel in de afzonderlijke PDFCONTROL-engine.

### Lokale documentconversie
PDF/Word/Excel/email worden voor tekstlezing lokaal naar begrensde Markdown-fragmenten omgezet; originele tekeningen en technische controles blijven behouden. Oude DOC-conversie heeft Microsoft Word nodig; ontbrekende ondersteuning geeft een fout. Herstel uitsluitend de geïsoleerde runtime met `pdfcontrol/runtime/python/python.exe -I integration/prepare_markdown.py --package pdfcontrol --wheels <map-met-gehashte-wheels>` in een schone stagingmap. De exacte wheels staan in integration/document-markdown-wheels.json; installeer met de bijbehorende requirements-lock, nooit in globale site-packages. Zonder --wheels controleert dit commando alle runtimechecksums. Conversie alleen maakt documenten niet noodzakelijk korter; paginering, hergebruik en gerichte lokale analyses beperken de context.

### Afzonderlijke fabriekscataloguscontrole (1.33.14)
Geef de bevestigde fabriek mee aan het PDFCONTROL-job. Een artikel kan geometrisch gemaatvoerd en aanwezig zijn, maar toch geen cataloguskoppeling hebben. Het rapport meldt dit afzonderlijk. Zonder bevestigde/geldige catalogus verschijnt expliciet dat deze controle niet uitgevoerd is. Naamnotaties met afzonderlijke technische gegevens bewijzen geen fysieke gelijkwaardigheid; andere lengtes/afwerkingen worden niet automatisch vervangen. Historische rapporten blijven historisch: open het nieuw gemaakte rapport.

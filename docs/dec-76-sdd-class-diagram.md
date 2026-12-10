# DEC-76 — SDD 3.1 Class diyagramı (Logical View)

Kayıt: 27 Kasım 2026, Sude (agent yardımıyla).

## Sonuç

- Tek UML class diyagramı: `docs/sdd/class-diagram.drawio` + `docs/sdd/class-diagram.png`.
- 12 kutu: Interviewer, Session, Candidate, GazeModel, CodeStimulus, AOI, Scanpath, Fixation, TrendingPath, Classification, Dataset, «enumeration» ExperienceLevel.
- 14 ilişki: 3 composition (Candidate◆GazeModel, Scanpath◆Fixation, CodeStimulus◆AOI), 2 yönlü association (Classification → Scanpath, Classification → TrendingPath), 7 association, 2 «use» dependency (Classification ⇢ ExperienceLevel, TrendingPath ⇢ ExperienceLevel; Sude'nin isteğiyle, enum bağlantısız görünmesin diye).

## Yöntem

- Kaynak: SRS 2.5 ERD (`docs/srs/erd.drawio`) ve entity tablosu; SRS 1.4.2 F1–F9; İrem'in sequence diyagramları (DEC-75, `docs/sdd/sdd-3.2.2-sequence-taslak.md`).
- ERD'deki 6 varlık (Interviewer, Session, Candidate, CodeStimulus, Scanpath, Dataset) aynı adlarla ve aynı attribute'larla sınıf oldu.
- ERD'de attribute olan kavramlar sınıfa çevrildi: Scanpath–Candidate ilişkisindeki predictedClass/noviceSim/experiencedSim → Classification; aoiSequence → Fixation listesi + AOI; experienceLevel → ExperienceLevel enum ve TrendingPath.
- Issue'daki örnek varlıklar (Session, Developer, Fixation, AOI, Scanpath, TrendingPath, Classification) eksiksiz var; Developer diyagramda "Candidate" (takım kararı, 26 Kasım 2026).
- Kurallar `.claude/skills/diagramming/SKILL.md` Class bölümü: attribute private (`-`), method public (`+`) parametreli; `ad : Tip`; liste attribute'u olan her yerde association çizgisi; iki uçta multiplicity; composition = parça bütünle ölür.
- Yazı boyutu: tüm yazılar 20 punto (27 Kasım 2026, Sude; raporda okunurluk, DFD ile aynı).
- Çizim: `experiments/dec-76/classes.py` draw.io dosyasını üretir; PNG aynı koordinatlardan SVG → Chromium (Playwright). draw.io'da açınca düzenlenebilir.

## Ölçümler

Ölçüm yok (tasarım çalışması).

## Sınırlamalar

- Makine/sisteme bağlı değil (diyagram).
- ERD'deki Dataset CONTAINS Scanpath ilişkisi çizilmedi (çizgi diyagramı kesiyordu); yerine Dataset → TrendingPath ("builds (offline)", Mehmet önerisi 27 Kasım) ve Dataset.buildTrendingPath() var. Dataset'in scanpath'leri STA'nın girdisi.
- Fixation → AOI ilişkisi çizgi yerine `aoiId : String` attribute'u ile gösterildi (çizgi diyagramı kesiyordu).
- Dataset de ExperienceLevel kullanıyor (buildTrendingPath parametresi) ama çizgisi yok; diyagram sade kalsın diye.
- MiroTalk, sınıf olarak yok (dış sistem; skill kuralı).
- Sınıf adları İrem'in sequence lifeline'larıyla (Session Controller, Analysis Service…) bire bir değil: sequence bileşen düzeyinde, class diyagramı veri/mantık düzeyinde. DEC-75 taslağında "DEC-76 class adları eşitlenmeli" notu var.
- Video için sınıf yok: analizden sonra silinir (SDD Intro saklama kararı).

## Sequence metotları → sınıflar (Mehmet sorusu, DEC-76, 27 Kasım)

Sequence lifeline'ları bileşen (component diagram, DEC-72); class diyagramı veri/mantık sınıfları. Eşleşme:

| Sequence mesajı | Bileşen | Kullandığı sınıf/metot |
|---|---|---|
| `giveConsent(answer)`, `saveConsent(candidateId)` | Session Controller → Database | `Candidate.giveConsent()`, Candidate kaydı |
| `fitModel(), measureError()` | Candidate Screen / Session Controller | `Candidate.calibrate()`, `GazeModel.fit()` |
| `analyze(video, calibration)` | Analysis Service | `GazeModel.estimate()`, `Scanpath.addFixation()`, `CodeStimulus.findAOI()`, `Classification.classify()` |
| `getTrendingPaths(codeId)` | Analysis Service → Database | `TrendingPath` (CodeStimulus'a göre) |
| `saveResult(class, confidence)` | Analysis Service → Database | `Classification` kaydı |
| `getSessions()`, `getSessionResults()`, `getResultDetail()` | Report Controller → Database | `Session`, `Candidate`, `Classification` |

## Novice/experienced etiketi (Mehmet sorusu, DEC-76)

Kaynak: SRS Tablo 2. EMIP'te sabit grup yok; self-rated expertise ve programlama yılı var. 101 expert / 90 novice ayrımı Aljehane et al. (2023)'ün 4 yıl (medyan) eşiği. Peitek et al. (2020): yazarların grupları (12 novice, 19 intermediate). Hangi dataset'in kullanılacağı kesinleşmedi.

## Todo

- Hangi dataset (EMIP / Peitek) ve hangi etiket ölçütü kullanılacak: karar bekliyor.

## SRS için cümle (SDD 3.1 metni)

### 3.1 Logical View

The logical view shows the key abstractions in the system as object classes.

### 3.1.1 Class Diagram

Figure X. Class diagram of DECODE

**Design rationale.** The classes reuse the entity names of the SRS ERD, and the Session Controller, Analysis Service and Report Controller of the sequence and component diagrams work on these classes. Each gaze-analysis step has its own class, so the gaze model can change without affecting classification. Scanpaths and TrendingPaths belong to one CodeStimulus, because STA compares only paths on the same code.

- **Entities:** Interviewer, Session, Candidate, CodeStimulus, Scanpath and Dataset come from the SRS; GazeModel, Fixation, AOI, TrendingPath, Classification and the ExperienceLevel enumeration are added for gaze analysis.
- **Relationships:** an Interviewer conducts Sessions, Candidates attend a Session, and each Candidate reads code and produces Scanpaths. Composition shows parts deleted with their owner: Fixations in a Scanpath, AOIs (code blocks) in a CodeStimulus, and one GazeModel per Candidate.
- **Comparison:** a Classification links one Scanpath with the two TrendingPaths (novice, experienced) of the same CodeStimulus. Dataset is used only offline to build trending paths.
- **Purpose:** the Classification keeps the predicted ExperienceLevel, both similarity scores and a reliability flag, which the Interviewer sees in the report. The webcam video has no class because it is deleted after the analysis; Fixations, Scanpaths and Classifications are stored.

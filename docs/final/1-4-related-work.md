## 1.4 Related Work

DECODE combines three building blocks: (A) the link between programming experience and eye movements, (B) Scanpath Trend Analysis (STA), and (C) gaze from a webcam, scanpath similarity and the interview setting. Table 1 compares 12 studies. We chose each one because it covers at least one block. No single study covers all three.

In this section, "expertise" means the performance or skill label used in a cited study. DECODE targets programming experience: novice or experienced.

| **Study** | **Algorithm** | **Dataset and hardware** | **Features and metrics** | **Strengths** | **Weaknesses** | **Difference from DECODE** |
|---|---|---|---|---|---|---|
| Aljehane et al. (2023) | Spearman correlation and Mann–Whitney U tests; no classifier | EMIP, 207 Java participants (101 experts, 90 novices, median split at 4 years; 16 without experience left out); SMI RED250 (infrared) | Fixation count and duration, line coverage, saccade length and duration, pupil dilation | Large sample; links cognitive workload and visual effort to expertise | No prediction model; aggregate metrics only; infrared tracker | DECODE predicts the experience of one person from the order of gaze, with a webcam |
| Peitek et al. (2020) | Six gaze linearity metrics; Needleman–Wunsch alignment to story and execution order; linear mixed models | 12 novice and 19 intermediate programmers; Java snippets; Tobii EyeX, 60 Hz | Vertical and horizontal reading order, regressions, saccade length | Shows that reading order differs with experience and code linearity | 31 participants; no classification; code linearity outweighs experience | DECODE uses reading order to classify, through STA trending paths |
| Peitek et al. (2022) | Correlation of efficacy with experience measures, gaze and EEG; no classifier | 37 participants, up to 32 Java snippets each; Tobii Pro Fusion, 250 Hz, and 64-channel EEG | Reading behaviour, cognitive load, speed and correctness | Public raw gaze; many snippets shared by all participants | Commonly used experience levels do not predict efficacy well; no novice/experienced groups | DECODE builds its trending paths from this data and classifies experience, not efficacy |
| Al Madi, Peterson, et al. (2021) | Random Forest (10-fold cross-validation); Wilcoxon and Friedman tests | Java data of Busjahn et al. (2015): 14 novices, 6 experts, 1,403 token samples; SMI RED-m, 120 Hz | Eight token-level metrics (e.g., first fixation, gaze duration, skip probability); token frequency and length | 72.3% accuracy in novice/expert classification | 20 participants; token-level precision needs a laboratory tracker | DECODE compares whole scanpaths over a 3×3 grid with STA, not token features |
| Ahsan & Obaidellah (2026) | Gradient Boosting, XGBoost, Random Forest; nested 10-fold cross-validation | 60 first-year students (66 recruited); 12 multiple-choice code questions; Tobii X2-30, 30 Hz | Five AOI metrics per participant (e.g., time to first fixation, total fixation duration, visit count) | Up to 76% accuracy with two levels, below 50% with three | One group of novices, split by quiz score; scanpath measures excluded | Supports our choice of two classes; DECODE uses the order of gaze instead of aggregate metrics |
| Eraslan et al. (2016) | STA: builds one trending path from commonly viewed AOIs | 40 participants, 6 web pages, 2 task types (12 conditions); Tobii T60 | AOI sequences with fixation counts and durations | Trending path is closer to individual scanpaths than other methods in 10 of 12 conditions | Web pages only; describes groups, does not classify | DECODE applies STA to source code, with the cells of a 3×3 grid as AOIs |
| Eraslan et al. (2020) | One STA trending path per group; Levenshtein similarity; assignment to the more similar group | 15 autistic and 15 neurotypical participants; 6 web pages; Gazepoint GP3 | AOI sequences on automatically segmented pages | Simple and interpretable; consistent across pages | About 60% accuracy, below an earlier 75% machine learning model | Same classification logic; DECODE applies it to programming experience on code |
| Ahsan & Obaidellah (2023) | STA per performance group; hierarchical clustering with relative Levenshtein distance | 60 students (66 recruited), 12 code comprehension tasks; Tobii X2-30 | AOI sequences; AOIs are the problem statement and individual code lines | Applies STA to code | Clusters did not separate the groups when AOI counts differ; novices only | DECODE compares one person with two trending paths of the same snippet, always with nine AOIs |
| Castner et al. (2020) | VGG-16 image features at fixations; local alignment of scanpaths | 54 dental students, 25 expert dentists; 10 dental radiographs; SMI RED250, 250 Hz | Semantic fixation embeddings, scanpath similarity | 93.7% expert/novice accuracy from scanpath comparison | Medical images; needs a deep model and a laboratory tracker | Same idea of scanpath similarity; DECODE uses STA on code and a webcam |
| Papoutsaki et al. (2016), WebGazer | Pupil detection and ridge regression in the browser, calibrated by clicks and cursor | 76 remote and 4 laboratory participants; ordinary webcams, checked against Tobii EyeX | Eye image patches, pupil position, cursor events; gives gaze points | No installation; runs in the browser | Error of about 4°; gives gaze points only | DECODE runs gaze-nc on the recorded video and adds AOI mapping, STA and classification |
| Fang et al. (2026) | Webcam tracker (WebGazer) and research tracker (Tobii Pro) recorded at the same time | 49 laboratory participants; code comprehension tasks | Semantic and token-level reading patterns | Webcams capture semantic reading patterns on code | Weak at token level; calibration was difficult for participants | Feasibility study without experience classification; supports AOIs larger than a line |
| Behroozi & Parnin (2018) | Seven classifiers in WEKA; Random Forest best | 11 participants; whiteboard and paper interviews; SMI head-mounted tracker, 60 Hz | Eight visual intake and nine saccade measures; self-reported stress | Predicts interview setting and stress (F-measure 0.88–0.97) | Very small sample; in person; wearable tracker | Predicts stress, not experience; DECODE works remotely with a webcam |
| **DECODE** | STA trending paths for novice and experienced groups; assignment to the more similar group | Trending paths from Peitek et al. (2022); Developer's webcam video (at least 720p, 30 fps) in a self-hosted MiroTalk SFU session | Sequences of 3×3 grid cells | No special hardware; remote; the result can be explained by the two paths | Webcam error limits the AOIs to large cells; trending paths come from infrared data; analysis runs after the session | — |

Table: Comparison of related work

### Group A: Experience and eye movements in programming

Aljehane et al. (2023) and Peitek et al. (2020) show that gaze on code is related to experience. Aljehane et al. study visual effort, and Peitek et al. study reading order. Both describe groups and do not predict the experience of one person. Peitek et al. also report that the linearity of the code affects reading order more strongly than experience does. This is why DECODE builds a separate pair of trending paths for each snippet.

Peitek et al. (2022) add a warning. Efficient programmers read code in a more targeted way, but commonly used experience levels do not predict efficacy well. An experience label is therefore not a measure of skill, and DECODE does not present it as one.

Al Madi, Peterson, et al. (2021) and Ahsan and Obaidellah (2026) go one step further and train classifiers. They reach 72.3% with token-level features and up to 76% with five AOI metrics. The second study falls below 50% with three levels, which supports our choice of two classes. Both classifiers summarise gaze as numbers and ignore the order in which code regions are read. DECODE tests that order. We do not assume that it works better than such features: Section 6 compares STA with two simple methods.

### Group B: Scanpath Trend Analysis

Eraslan et al. (2016) introduced STA, which combines the scanpaths of a group into one trending path over areas of interest (AOIs). They used it to describe groups on web pages. Eraslan et al. (2020) turned it into a classifier: they built one trending path per group and assigned a person to the group with the more similar path, using Levenshtein distance. The accuracy was moderate (about 60%), but the method is simple and interpretable.

Ahsan and Obaidellah (2023) applied STA to code. Their clusters grouped the paths by stimulus instead of by performance. The authors explain this mainly by the different number of AOIs in each stimulus. They did not classify individual programmers.

DECODE uses STA (Eraslan et al., 2016) with the classification logic of Eraslan et al. (2020). It avoids the problem of Ahsan and Obaidellah (2023) in two ways: a Developer is compared only with the paths of the same snippet, and every snippet has the same nine AOIs.

### Group C: Webcam gaze, scanpath similarity and interviews

**Webcam gaze.** Papoutsaki et al. (2016) showed that a webcam tracker can run in the browser without installation, with an error of about 4°. Fang et al. (2026) compared a webcam with a research tracker during code comprehension. The webcam captured semantic reading patterns but was weak at token level. DECODE therefore uses the cells of a 3×3 grid as AOIs, not tokens or lines.

**Scanpath similarity.** Castner et al. (2020) separated experts from novices with 93.7% accuracy by comparing scanpaths on dental radiographs. Their stimuli are images, and their method needs a deep model and a laboratory tracker. Nevertheless, the study shows that scanpath similarity can carry information about expertise outside the web pages of Eraslan et al. (2020).

**Interviews.** Behroozi and Parnin (2018) predicted stress from eye movements in technical interviews. The sample was very small (n = 11) and the target was stress, not experience, but the setting is the one DECODE is designed for.

**Similar systems.** Two systems use a webcam to follow gaze in remote sessions, for other purposes. LookAtChat (He et al., 2021) shows who is looking at whom in a video meeting. It uses WebRTC and an eye-tracking module inspired by WebGazer, and was tested with 20 participants. EyeGazer (Xobin, n.d.) is a commercial feature that reports when a person looks away from the screen during an online test. Neither of them maps gaze to code or estimates experience.

**Gaze model.** DECODE does not train its own gaze model. We first tested two pretrained models on the same recording of one person: MediaPipe Face Landmarker (Lugaresi et al., 2019) had a median error of 3.4° and L2CS-Net (Abdelrahman et al., 2022) 0.9°. We later compared L2CS-Net with gaze-nc (kkrausse, 2026a, 2026b), which uses the nine calibration points as an input of the model. In other recordings of one person, the median error was 38.7 mm with L2CS-Net and 17.8 mm with gaze-nc, about 3.7° and 1.7° at 60 cm. We therefore selected gaze-nc. Its weights allow non-commercial use only. It processes the recorded video after the session, unlike WebGazer, which runs in the browser during the session.

### Choosing the dataset

The trending paths need public data from novice and experienced programmers. Following the supervisors' guidance, a dataset is usable only if all its participants have:

- the same programming language,
- experience information from which novice and experienced groups can be formed,
- the same task, which means reading the same code.

The third criterion matters most, because a trending path depends on the code. We reviewed 11 public datasets.

| **Dataset** | **Language** | **Participants** | **Experience information** | **Raw gaze (x, y, time)** | **Same code for all** | **AOI level** |
|---|---|---|---|---|---|---|
| **Peitek et al. (2022)** | Java | 39 recorded, 37 analysed by the authors | Years of programming and other self-reported measures | Yes | Yes: 32 snippets, but not everyone finished all | None; we add a 3×3 grid |
| EMIP (Bednarik et al., 2020) | Java (95.8%), Python, Scala | 216 | Self-rated expertise, years of programming | Yes | Yes: 2 programs | Token, with line numbers (Al Madi, Guarnera, et al., 2021) |
| Corrected EMIP (Al Madi, Guarnera, et al., 2021) | Java, Python | 159 | Via EMIP metadata | No, fixations mapped to tokens and lines | Yes: 2 programs | Token and line |
| Peitek et al. (2020) | Java | 12 novice, 19 intermediate | Group labels | Yes | Yes: 10 programs | Line and block |
| Busjahn et al. (2015); Al Madi, Peterson, et al. (2021) | Java, pseudocode | 14 novice, 6 expert | Group labels | n/r | Partly: 2 of 6 programs shared | Token; data not checked |
| McChesney & Bond (2021) | Java | 30 (14 with dyslexia) | Self-rated, mostly "medium" | Yes | Yes: 3 programs | Line and code part |
| Abid et al. (2019) | Java | 13 novice, 5 expert | Group labels | Processed (iTrace) | No: 63 methods | Line and column |
| Fang et al. (2026) | n/r | 49 laboratory, 10 remote | None | Yes | n/r | n/r |
| EyeTrans (Zhang et al., 2024) | Java | 27 | None | Yes | No: 162 methods | Token |
| Wallace et al. (2025) | Java | 10 | None | n/r | No: 40 summaries | Token |
| Al Madi & Khan (2018) | English text, no code | 8 | n/r | Yes | n/a | n/a |

Table: Public eye-tracking datasets on code reading (n/r = not reported, n/a = not applicable)

| **Dataset** | **Licence** | **Eye tracker** | **Access** | **Decision** |
|---|---|---|---|---|
| **Peitek et al. (2022)** | CC BY 4.0 (data; Peitek et al., 2023), CC BY-SA 4.0 (snippets) | Tobii Pro Fusion, 250 Hz | OSF, GitHub | **Selected** |
| EMIP | CC BY-NC-SA (paper), CC BY 4.0 (website) | SMI RED250, 250 Hz | OSF | Not used: only 2 programs; possible second test |
| Corrected EMIP | n/r | SMI RED250, 250 Hz | GitHub, OSF | Not used: only 2 programs, no raw gaze |
| Peitek et al. (2020) | CC BY-SA 4.0 | Tobii EyeX, 60 Hz | GitHub | Not used: no experienced group |
| Busjahn et al. (2015) | n/r | SMI RED-m, 120 Hz | OSF | Not used: 20 participants, only 2 shared programs |
| McChesney & Bond (2021) | n/r | Tobii, 120 Hz | figshare | Not used: unbalanced labels |
| Abid et al. (2019) | CC BY-ND 4.0 | Tobii X60, 60 Hz | Zenodo | Not used: different code per participant |
| Fang et al. (2026) | n/r | Tobii Pro and WebGazer | IEEE DataPort (subscription) | Excluded: no labels; reference for webcam accuracy |
| EyeTrans | CC BY 4.0 | Tobii Pro Fusion, 60 Hz | Zenodo | Excluded: no labels, summarisation task |
| Wallace et al. (2025) | n/r | Tobii Pro Fusion, 120 Hz | Zenodo | Excluded: no labels, summarisation task |
| Al Madi & Khan (2018) | n/r | EyeLink 1000 | GitHub | Excluded: not code reading |

Table: Licence, eye tracker, access and decision for each dataset

We selected Peitek et al. (2022). It meets all three criteria, gives raw gaze at 250 Hz under an open licence, and offers 32 shared snippets, so we could choose snippets that suit our grid. EMIP has more participants but only two programs.

### Forming the experience groups

The dataset has no ready novice and experienced groups. We split the 39 recorded participants at the median of their self-reported years of programming, which is 6 years. Participants with more than 6 years are experienced (19), the others are novice (20). The boundary is our own choice, but the method is not new: Aljehane et al. (2023) also split participants at the median of their years of programming (4 years in their data). Splitting by years of Java instead (median 3 years) still ranks LengthOfLast first.

The authors analysed 37 participants. They excluded one person whose eye tracker could not be calibrated and one with outlying response times. We did not apply their outlier rule.

### Choosing the snippets

Each snippet needs a novice and an experienced trending path, so the smaller group limits both. We ranked the 32 snippets by the size of the smaller group, counting only participants who did not skip the snippet. Then we took the first four that pass two checks:

- **Participants:** at least 8 in each group.
- **Cell size:** half of a grid cell is higher than 2.2°, the larger of the two webcam fixation errors that we had measured with L2CS-Net (1.8° and 2.2°) when we chose the snippets. Otherwise a gaze point in the middle of a cell could move to the next one.

| **Code** | **Snippet** | **Image (px)** | **Read without skipping (experienced / novice)** | **With gaze data (experienced / novice)** |
|---|---|---|---|---|
| A | LengthOfLast | 747 × 435 | 19 / 18 | 19 / 17 |
| B | InsertSort | 615 × 385 | 18 / 17 | 18 / 17 |
| C | ArrayAverage | 593 × 310 | 17 / 17 | 17 / 16 |
| D | DumpSorting | 736 × 735 | 18 / 16 | 18 / 15 |

Table: Selected snippets and number of participants

One novice has no eye-tracking file, so the last column is smaller for three snippets. Palindrome and Power ranked high but failed the second check: their images are so wide that half a cell is only 1.4° and 1.7° high. The cell sizes depend on the screen. They were calculated for a 15.6-inch display at 60 cm, where half a cell of the selected snippets is 2.4° high.

### The gap that DECODE addresses

Work that predicts experience (Al Madi, Peterson, et al., 2021; Ahsan & Obaidellah, 2026) does not use reading order as the basis of classification. Work that models reading order with STA (Eraslan et al., 2016, 2020; Ahsan & Obaidellah, 2023) has not been used to classify programmers. Work on webcams (Papoutsaki et al., 2016; Fang et al., 2026) stops at gaze points or reading patterns. To our knowledge, no study combines STA-based classification of programming experience with webcam gaze in a remote interview. DECODE addresses this gap by comparing a Developer's scanpath over a 3×3 grid with a novice and an experienced trending path.

The review also sets four limits:

- **Error against line height.** One line of code covers about 0.5°, which is less than the error of any webcam method above. DECODE can therefore show the region that was read, not the line.
- **Two sources.** No reviewed dataset has webcam recordings with experience labels. The trending paths come from an infrared tracker and the Developer's scanpath from a webcam. The grid reduces this mismatch but does not remove it.
- **Fixed snippets.** A Developer can only be classified on a snippet of the dataset, and only in Java.
- **Self-reported labels.** Years of programming are less reliable than a proficiency test.

The accuracy of about 60% in Eraslan et al. (2020) also shows that an STA classification can be wrong. DECODE therefore gives its result as extra information for the Interviewer, not as a hiring decision. Sections 1.5.4 and 1.5.5 list the limitations and assumptions of the whole product.

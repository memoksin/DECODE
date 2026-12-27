### 1.5.3 Identified Stakeholders and Design Concerns

DECODE has four stakeholders. Only the Developer and the Interviewer use the system directly.

| **Stakeholder** | **Role** | **Main interest** |
|---|---|---|
| Developer | Is interviewed, gives consent, calibrates and reads the code | Privacy and fair treatment |
| Interviewer | Runs the session and receives the report; may be an HR specialist or an engineer | A result that is easy to understand and shows how reliable it is |
| Company | Employs the Interviewer, runs the server and makes the hiring decision | Low cost, legal use of personal data |
| Researchers | Study code reading and STA; include our team and supervisors | Repeatable results and an honest evaluation |

Table: Stakeholders

A design concern is a question that a stakeholder has about the system. The table shows where the design answers it.

| **Concern** | **Raised by** | **Design decision** | **Section** |
|---|---|---|---|
| Who sees my face, and for how long? | Developer | Recording only after consent; video deleted after the analysis; never sent by e-mail | 1.3.5, 2.6.3 |
| What happens if I decline? | Developer | Only the analysis is cancelled; the interview continues | 2.6.2 |
| Can my camera or glasses change the result? | Developer, Interviewer | Accuracy check before and after reading; warning in the report | 1.3.3, 2.6.1 |
| Why did the system choose this class? | Interviewer, Developer | Report shows the similarity to both trending paths, not only the class | 1.5 |
| Does it disturb the interview? | Interviewer | DECODE runs inside the call; the analysis starts after the session | 2.6.2 |
| Can I base a hiring decision on it? | Company, Interviewer | No; the report says that it is extra insight only | 1.3.5, 6.1 |
| What does it cost to run? | Company | Open-source platform, no special hardware; non-commercial gaze model must be replaced for a product | 1.3.1 |
| Can the result be repeated? | Researchers | Fixed versions; public dataset; saved trending paths | 2.6.1 |
| Can one step be changed and tested alone? | Researchers | Separate analysis steps that exchange files | 2.6.4 |

Table: Design concerns and the decisions that answer them

Two concerns pull in opposite directions. Researchers would like to keep the videos to repeat the gaze analysis with a better model, but the Developer needs them to be deleted. We decided for the Developer: only the gaze points, the scanpath and the result are kept, so a later gaze model cannot be tested on old interviews.

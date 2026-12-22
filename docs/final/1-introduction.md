# 1 Introduction

## 1.1 Purpose

This report is written for the seven supervisors of CNG 491. It uses two actors. The **Developer** is the person who is interviewed and reads the code. The **Interviewer** is the person who runs the interview, and may be an HR specialist or an engineer. Some diagrams label the Developer as "Candidate".

In a remote technical interview, the Interviewer sees the Developer's answers and final code. The Interviewer does not see how the Developer reads code. Eye-tracking studies show that reading behaviour on code is related to programming experience (Aljehane et al., 2023; Peitek et al., 2020).

Scanpath Trend Analysis (STA) combines the scanpaths of a group into one representative trending path (Eraslan et al., 2016). It has been used to compare groups of programmers (Ahsan & Obaidellah, 2023). To our knowledge, it has not been used to estimate the experience level of one programmer. DECODE addresses this gap with one research question:

**Can the order in which one person reads a piece of code, recorded with a webcam, show whether that person is a novice or an experienced programmer?**

DECODE answers it by comparing the Developer's scanpath with two trending paths for the same code, one from novice and one from experienced programmers. The more similar path gives the estimated class.

The project is important for two reasons. First, it gives the Interviewer a second kind of evidence, collected in the same way for every Developer. Second, it tests whether a method designed for groups and laboratory eye trackers also works for one person and an ordinary webcam.

## 1.2 Scope

The scope is deliberately narrow:

- **Two classes:** novice and experienced. DECODE does not give a score or a finer level.
- **One activity:** reading a short piece of code. Writing and debugging code are not analysed.
- **One language:** Java, on the code snippets of a public eye-tracking dataset, because each snippet needs its own pair of trending paths.
- **Analysis after the session:** nothing is classified during the interview.

DECODE does not make a hiring decision, does not train its own gaze model and does not collect its own labelled training data.

The benefits are an interview without special hardware or installation for the Developer, and a result that the Interviewer can follow, because it shows the similarity to both groups.

The goals are:

- Estimate the programming experience of a Developer remotely during technical interviews.
- Verify whether STA trending paths can be used to estimate the experience level of an individual programmer.
- Give the Interviewer additional insight that supports their decision without overriding it.
- Preserve the privacy of the Developer while analysing their gaze.

The objectives are:

- Review the literature on classifying programmers by experience from eye-tracking data.
- Choose a publicly available eye-tracking dataset from which experience groups can be formed.
- Generate novice and experienced trending paths with STA and evaluate them on held-out participants.
- Extend an open-source video platform (MiroTalk SFU) to record the Developer's webcam while they read code.
- Map the Developer's gaze to a 3×3 grid of areas of interest (AOIs) over the code, generate their scanpath and classify it.

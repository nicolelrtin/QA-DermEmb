# Reading report: mahmood2026_perineuriomatous_nevus

Read on 2026-12-01 against READER_INSTRUCTIONS.md, version beta 1.

## The paper

A single case report with a literature discussion (Mahmood and Chow, Dermatopathology 2026): a perineuriomatous melanocytic naevus on the forearm of a 73-year-old man, described clinically, on dermoscopy, on histopathology and by immunohistochemistry, followed by a summary of earlier reports and a differential diagnosis. About three quarters of the body text was in scope. Left out: the patient's cancer history and its treatment, age and sex distributions, follow-up and outcome, and the count of cases first submitted as desmoplastic melanoma.

## What was recorded

Eleven lesion records: three cases (the forearm lesion and the two lower-back naevi), three study groups (all from other authors' papers, reported second hand), and five typical presentations (perineuriomatous naevus, desmoplastic melanoma, dermatofibroma, other naevi in the differential, congenital and acquired naevi). There are 133 notes: 123 observational, 9 mechanistic, 1 causal, none consensus; 106 present, 26 absent, 1 counted (3 of 4). By method: 50 histopathology, 53 immunohistochemistry (entered as "other"), 20 naked eye, 10 dermoscopy.

Quote check: all 144 quotes (11 in the records table, 133 in the notes table) were found in the text file after collapsing runs of whitespace to one space in both. None needed fixing.

## Where the instructions were unclear or did not fit

1. **Immunohistochemistry does not fit present/absent, and "one feature per note" multiplies it.** "Occasional scattered spindle cells also showed positivity for SOX10, S100, and MART-1, although the majority of spindle cells were negative" and "negative or only focally positive in the spindle-cell component" are neither present nor absent. I entered them as present, with the wording in the feature. Plainly negative stains ("HMB45, PRAME, and desmin were negative in both components") I entered as absent, so the feature text names the stain and the value carries the result; the instructions do not say whether that is intended. Splitting each marker by tissue component gave 53 of the 133 notes. A rule for stains (marker, component, result) would help.

2. **Other authors' lesions.** "McAfee et al. report … a series of eight cases" and "Almashad et al. found that three of four cases …" are real lesions, but not this paper's. I made them study groups with cited = yes; the definition ("a set of real lesions … that the paper reports on together") does not say whether second-hand series count, or whether they belong in the typical presentation. "One report describes a patient with multiple soft, pale papules on the trunk" is several lesions on one patient with no number given: not a case (one lesion), and a study group with an empty count.

3. **"Two lesions on one patient give two rows"** when the paper describes them only together ("Two pigmented papules, consistent with nevi, were identified on the lower back"). I wrote two identical rows with one identical note each, which adds nothing over one row with a count of 2.

4. **The cited column.** The rule turns on whether "the sentence carries a reference". Section 3 opens "The current literature describes different aspects of PN as follows", and then many sentences carry no reference ("Most reported PN cases are solitary"). I marked those cited, against the letter of the rule. Elsewhere a sentence without a reference follows one with it ("It shows cytologically atypical spindle cells with mitoses …" after "[12,13]"); those I marked not cited, by the letter. Table 1 mixes the literature with this case and has no references. The two choices are inconsistent, and each is flagged in the comments.

5. **Which words make a statement hedged.** The examples cover "may", "can", "occasionally". The paper mostly uses "usually", "typically", "generally", "often", "most cases". I left these as plain and flagged each. "Most cases exhibit the BRAF V600E mutation" is a proportion without numbers, which no value fits.

6. **A feature that is observed in one place and explained in another.** The case description gives the dermoscopic and clinical findings without reasons; the Discussion then explains four of them ("The central amorphous pink background reflects the amelanotic dermal component …"). I wrote a second, mechanistic note for each, so those features appear twice for the same lesion. The instructions do not say whether to add a note or to upgrade the first. These explanations are also tissue correlates of a surface sign, which is not quite "a biological process that comes from the condition". "White scale secondary to background xerosis" has a stated reason that is not the lesion at all; I left it observational.

7. **Features implied through an absence.** "The absence of a central white, scar-like patch on dermoscopy, together with the absence of a 'dimple sign' … argues against this diagnosis" implies that dermatofibroma shows both, without saying so. Rule 8 (do not fill gaps) and rule 9 (record when unsure) pull in opposite directions; I recorded them under dermatofibroma as hedged, with a comment. For the same reason I did not make a record for metastatic melanoma from "bland cytology, absence of mitoses, and a biphasic transition pattern do not support metastatic melanoma", which is the less consistent choice of the two.

8. **One statement about several diagnoses.** "The spindled components of other nevi in the differential diagnosis usually retain expression of melanocytic markers" covers three or more diagnoses. "One row per diagnosis" would mean copying it onto each; I kept one record and listed the diagnoses in it.

9. **Measurements and palpation.** Sizes ("7 mm", "tumour thickness measured 6 mm", "median size of 7.5 mm (range 5–12 mm)") and the Ki67 index ("<1%") are not present/absent features; I put the number in the feature text and left the percent column empty, since that column counts lesions. "Non-tender", "soft" and the dimple sign are found by touch; how_seen has no value for that and I used naked eye.

10. **Lesions mentioned with no appearance stated.** The seborrhoeic keratoses, cherry angiomas, earlier melanomas (Breslow thickness only), blue naevi and basal cell carcinomas in the history got no record. "One row for each lesion … that the paper says something about" could be read to include them.

11. **Quotes and the text file.** Two sentences are cut by a page break and running header in the text file ("p16 and … BAP1 showed retention", "the Ki67 … proliferation index remains low"), so only one half could be quoted; for p16 in the case I quoted a Discussion sentence instead. Table 1 has no numeric cells and its row labels are displaced from their cells in the text file, so "quote the row label" could not be followed; I quoted the cell text. Figure legends are lists of fragments, not sentences, so "no longer than two sentences" has no clear meaning there.

12. **Body site as appearance.** "Pure DM usually occurs in older patients on sun-damaged skin of the head and neck" went into the body_site cell of the record and not into a note; whether "sun-damaged skin" is a feature of the lesion is open.

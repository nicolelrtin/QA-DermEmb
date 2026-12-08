# Reading report: fried2021_dermoscopy_delphi

Read on 2026-12-04 under version 3 of the lesion-record annotation instructions.

**What kind of paper.** A modified Delphi survey of 26 pigmented lesion and dermoscopy experts, who voted on which diagnoses and which dermoscopic features dermatology residents should know. It describes no lesions of its own. Everything recordable sits in Tables 1 to 3, which list, per diagnosis, the features and the share of the panel voting for each in two rounds. The running text holds methods, panel demographics and discussion of education.

**What was written.** 31 records, all `typical_presentation`; no `case`, `study_group` or `diagnostic_rule`. 112 notes, all seen by dermoscopy, all `consensus`, all `direct`, with `agreement` set to the round 2 share. The tables were read from the tables file only. Each note quotes its table row as printed there, votes included, which is also what tells apart rows with the same label under different diagnoses.

**Passages considered and left out.**

- Features marked as not reaching consensus, or below 70% in round 2 (for example rosette sign under basal cell carcinoma, rhomboidal structures under pigmented actinic keratosis, globular pattern under Spitz nevi, blurring of band borders under melanoma of the nail): rejected consensus items.
- Three rows that carry the "did not reach consensus" footnote although their round 2 share is above 70%: short fine telangiectasias (superficial BCC), 88%; surface scale under pigmented actinic keratosis, 100%; sharp, cut off borders under lichen planus-like keratosis, 84%. The instructions say the table's mark decides, whatever the percentage, so no note. These footnote letters may be printing errors in the paper and deserve a second look.
- Poroma, halo nevus, melanoma arising within a nevus, nevoid melanoma, desmoplastic melanoma, onychomatricoma, onychopapilloma, lichen planus, psoriasis, vasculitis, Merkel cell carcinoma: diagnoses that did not reach consensus and have no feature rows.
- "Dermoscopic features of the face" with its one row, pseudonetwork pattern: the heading is a body site, not a diagnosis.
- "Dermoscopy of nails", "Trichoscopy" and "Dermoscopy of mucosal surfaces": site or technique headings with no features.
- Figure 2 (four images offered for comma-shaped vessels in intradermal nevi, one rejected): pictures with vote counts and no description of the lesions.
- Discussion, scabies has "highly characteristic dermoscopic findings": no finding is named in the sentence; the scabies record rests on its table row only.
- Discussion, the panelist remark that "any features concerning for melanoma would trump benign features": an argument about teaching, not a description.

**Where the instructions did not fit.**

- The continued Table 1 opens its right column with four feature rows and no diagnosis heading. I read the first two that reached consensus (glomerular (coiled) blood vessels; hairpin vessels, usually with whitish halo) as the continuation of squamous cell carcinoma, by reading order, and said so in the comments. A reviewer who thinks this is a guess should delete those two notes.
- "Atypical fibrillar pattern" is printed flush left like a diagnosis but has two rounds of votes like a feature; I placed it under acral lentiginous melanoma, the diagnosis above it.
- The rule that occurrence is `required` unless the wording qualifies it sits uneasily with lists that read as alternatives without saying so: the four Spitz nevi patterns and the long melanoma overview list cannot all be required in one lesion. I kept `required` because only the benign nevi and acral nevi headings use the word "patterns".
- The diagnosis-level vote (round 1 share for including the diagnosis) has no column; it is visible only inside the record quote.
- Several classes were uncertain (actinic keratosis, Bowen disease, keratoacanthoma, simple lentigo, Spitz nevi); seborrheic keratosis, lichen planus-like keratosis, clear cell acanthoma, sebaceous hyperplasia and subungual hemorrhage went to `OTHER`.
- "White shiny lines (crystalline structures)" has an identical row, votes included, under the melanoma overview and under amelanotic/hypomelanotic melanoma. For the second I started the quote one row earlier so the two can be told apart.

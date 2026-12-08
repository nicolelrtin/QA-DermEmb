**Fried 2021**
record_id R35 is indicated as having hedged firmness with present comma-shaped blood vessels, but the direct quote 
> "gives an example of an image that was rejected by the panel as not sufficiently representative of the designated feature, in this case comma vessels" 

is not well represented by the data records kept by the agent. I don't know if there is a better data representation here; i don't think this belongs in our dataset because it uses an image as a counterexample. not textual evidence. 

**Garbe 2025**
Missing Record and notes for "Nodular melanoma (NM) may lack the previously mentioned diagnostic features." (referring to N1-11 I think); plus the EFG rule

R2, invasive melanoma, should be the same N15-N20 PLUS the R2 notes by the section "Melanoma is dermatoscopically characterized by an asymmetry of structures and multiple colors – Figs. 2 and 3. Characteristic dermatoscopic features of melanoma include atypical pigment network, irregular brown-black dots/globules/clods, irregular streaks (lines), irregular blotch/hyperpigmented areas, white shiny streaks/lines, and regression structures. Additional criteria e.g., blue-white veil and polymorphic vessels are common in invasive melanoma." in other words, parts of the record can be duplicated to be completely representative of the invasive melanoma. 

Similarly N35 R3 is read wrong. the feature is "|   |
|---|
|most of the mentioned dermatoscopic criteria|" but the text is the opposite: *"Amelanotic melanoma lacks most of the mentioned dermatoscopic criteria"* . better attention must be taken to annotate these properly. This would be a stated absent of the previous criteria (duplicated into this record to show absence. )

[Note:] Later these show all be row wise with the diagnosis as a column as well. But i get for review it can be in this format for recordkeeping

R5: should hedged be the same as optional? I don't think so. As shown by N50/N51 and the additional criteria for invasive melanoma (R2)

"|N60|R8|previously mentioned diagnostic features|" Need to be explicit about which previously mentioned. an agent should be capable of determining which features are being referred to. 

overall feedback is be careful with subtypes, optional features, and which features are being referred to. we wanted a record of individual characteristic lesions, not just paper notes, so you can duplicate and edit a vector when features are repeated. Furthermore, we can discuss this, you can duplicate and add/remove a vector if features are "optional". If X presentation has A, B, sometimes C and D, we can have a vector (X, A, B, C, D),  (X, A, B, C) and (X, A, B). Is that too much to ask for? I'm getting tired of reviewing this since there were a number of revisions to make. 

**Mahmood 2026**
N37 - N57 I don't think there is a point to having molecular notes for this dataset. 
R4 is looking good
I think N67 - histological descrip, not needed. N68-70 disucssion of where it sits; dermis and subdermis is good/okay, as long as this language can be standardized later since it is not morphological. If it is identifiable with clinical imaging or dermoscopy, that is best. **Soft rule: We are interested in features that *can* be identified at the clinic; by eye or by clinical imaging or dermoscopy, or expert witness. We do not want features that require histology or biopsy.**. 
N71-101 seem like molecular/cellular morphologies which cannot be seen with noninvasive measures. those would be removed
"Solitary" should be reported as hedged from the table 1 on page 8.

Not sure I follow the logic on how Record 4 was documented but it seems to be clinical prepresntation which is ok.

In my reading, r5 r6 written diagnoses are not explicitly described so the notes taken for these records don't really make sense. 
R7 doesn't make sense to me either. I'm not sure we need R5-R11 at all, though i only checked r5-7, r9-11. 

Takeaways: This was a better case of documenting different lesions mentioned in the text, but better discretion was needed to (1) document actual notes/characteristics that belonged to each lesion record and (2) determine that many of these lesions were not described with clincical presentation at all and should not be included. Similarly some of the lesions (R2,3) were just mentioned as other nevi on the body but no real description was given. 

**Menzies 1996**
Very important for recordkeeping on this paper: "Here, for an invasive melanoma to be diagnosed, it must have neither of the 2 morphological negative features and 1 or more of the 9 positive morphological features." 

For the purposes of this database/recordkeeping/annotations, I don't think we need to concern ourselves with "melanomas in the training set" specifically (as a record)

N1,R1 should not be included (as we mentioned)

Featureless pigmented melanomas (R4) was the first lesion-record from the paper that I was able to pick out.

I think this is an interesting helpful record:
"Pigmented basal cell carcinomas may prove difficult to differentiate from hypomelanotic melanomas; however, the former often have maple leaf-like areas and multiple blue/ gray globules, which are rarely seen in melanoma." (page 3)
BCC : maple leaf-like areas; blue/gray globules
Melanoma: absent (hedged) maple leaf-like areas; blue/gray globules
This may have been attempted in R12 but I don't see the connection clearly. 

I concede the text preceding this statement is hard to vectorize the instances, I can't even tell how the agent annotated this task. 

Table 2 is maybe the most helpful singular instance to prioritize in this paper, paying special attention to Negative features (in all invasive melanomas) and Positive (at least one feature!). If there is too much ambiguity to annotate, this is the most helpful passage to focus on. 

Superficial spreading melanoma doesn't seem like a great record since the text evidence is weak. 

Another noteworthy passage: "Featureless pigmented melanomas were thinner than the hypomelanotic variety. All had a pigmented net¬ work, indicating their melanocytic origin. In a previous report that used the magnification of hand-held surface microscopes, 41% of invasive melanomas lacked a net¬ work.12 As stated by Soyer et al,17 degrees of asymmetry of pattern cannot be readily expressed in simple clinical methods to diagnose melanoma. However, gross asym¬ metry of pigmentation pattern was"

Helpful hedging/present/absent/optional record around a telangiectase note:
"telangiectases can be seen in 50% of all invasive melanomas, but they lack the specificity to be a useful clinical discriminant.9 However, in hypomela¬ notic lesions, they may be an important clue to malig¬ nancy. Telangiectases are usually inconspicuous in com¬ mon dermal nevi and thus may be distinguished from hypomelanotic nodular melanomas in some cases."

Takeaway: this paper was pretty difficult to annotate, for a human or agent. A lot of the records were hard for me to verify, meaning I could not verify any of them exactly even though the paper was short. If we could figure out a better system for a paper like this, which I hope the notes I gave above help with, then I will have much higher confidence in our ability to annotate other papers.


-----
Future steps: I realize other NEM tasks are much more structured. The task would be doable by a human so I believe an agent would be able to do it as well. This was a pretty intensive beta run, and the first round of annotations is far from a final product. A set of rules would have to be more complex than I could come up with. But a set of task/annotation instructions would be instrumental for repeatability and making this a formalized process. A good heuristic would be to hedge towards sparsity rather than create false records, since we saw a lot of false records here. It would be hard to cover every edge case, and we don't want to, but having a harness on an agent would be good.
Possible solutions I can think of:
1. Harness
2. Skill creation: "Lesion-record paper annotation"
3. have two agents per paper, a notetaking agent and a reviewer/supervising agent that checks for correctness and consistency.
4. Multi agent system (more than 2 agents, more responsibilities/specializations)
We could do any or all of these solutions. What would be best to facilitate improvement towards a sustainable system?
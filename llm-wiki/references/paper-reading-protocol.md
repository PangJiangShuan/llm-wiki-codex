# Paper Reading Protocol

Use this when the user asks for a true paper deep dive, close reading, detailed interpretation, implementation analysis, formula explanation, or expert report.

## Objective

Produce a reading report that feels like an expert has actually read the paper carefully.

This is not an abstract rewrite.

This is not a summary generated from title plus conclusion.

This is a section-aware reading that explains:

- where the paper starts
- what claim it is trying to establish
- how each section supports that claim
- what the formulas mean
- what implementation choices matter
- what the experiments do and do not prove

## Language Policy

Default to the user's working language.

Use this rule:

- if the user clearly wants Chinese, write the report in Chinese
- if the user clearly wants English, write the report in English
- if the user explicitly asks for both, create two separate files with mutual links

Do not default to bilingual output unless the user asks for it.

## File Location

Deep reading reports belong in:

- `wiki/deep-dives/<slug>.md`
- or for bilingual output:
  - `wiki/deep-dives/<slug>.zh.md`
  - `wiki/deep-dives/<slug>.en.md`

Do not save deep reading reports under `wiki/sources/`.

`wiki/sources/` is for concise source summaries.
`wiki/deep-dives/` is for full expert reading reports.

## Reading Pipeline

Always read in this order when possible:

1. source summary already in the wiki
2. original paper metadata from `raw/articles/`
3. original PDF from `raw/attachments/`
4. appendix, supplementary material, or official repo when needed for implementation clarity

Prefer direct PDF parsing over abstract-only reading.

Preferred PDF tooling order:

1. `pymupdf4llm`
2. `pymupdf`
3. `pypdf`

If the needed reader is missing, install it.

## Minimum Reading Standard

Before writing, inspect all of these when available:

- abstract
- introduction
- method section
- main equations
- figures describing architecture or training flow
- experiment setup
- ablations
- appendix or implementation details
- conclusion

If the paper is technical, do not stop at the abstract and headline tables.

## Close-Reading Structure

Unless the user asks for a different format, the report should cover these sections in order:

1. Story opening
   Explain the field context and the real tension the paper is entering.
2. The paper's starting point
   State the motivating intuition or research bet in plain language.
3. What problem the paper is actually solving
   Distinguish the public framing from the precise technical problem.
4. Section-by-section reading
   Follow the structure of the paper and explain what each major section contributes.
5. Core method
   Explain the architecture, data flow, prediction target, and training objective.
6. Formula interpretation
   Explain each important equation, variable, and design implication.
7. Implementation details
   Capture tokenization, masking, backbone, optimizer, schedules, batch sizes, dataset mixture, and evaluation protocol.
8. How the experiments support the thesis
   Explain what each table or ablation is trying to prove.
9. What is easy to misread
   Call out claims that sound bigger than the evidence.
10. Limits and open questions
   Separate demonstrated results from extrapolation.
11. Final judgment
   State what this paper changed, and what it did not.

## Formula Standard

When a paper contains equations:

- explain the purpose of each important equation
- define the symbols in plain language
- explain why the formulation is chosen over the obvious alternative
- note when the derivation is omitted or only sketched in the paper

Use markdown math:

- inline math uses `$...$`
- display math uses `$$...$$`

Do not use code fences for formulas.

## Implementation Standard

A serious deep dive must extract the practical details someone would need to reproduce or meaningfully audit the method.

Look for:

- input construction
- preprocessing
- masking or corruption strategy
- architecture details
- predictor head details
- loss choice
- stop-gradient / EMA / teacher mechanics
- optimization schedule
- dataset composition
- probe or finetuning protocol
- compute budget

If a result depends heavily on evaluation design, say that explicitly.

## Evidence Discipline

Distinguish:

- what the paper explicitly demonstrates
- what is a reasonable interpretation
- what remains an extrapolation

This matters especially for papers that gesture toward world models, reasoning, planning, or general intelligence.

## Knowledge Graph Discipline

If the report adds or updates graph-like content, only promote true knowledge entities:

- concepts
- methods
- datasets
- tasks
- systems
- people

Do not treat reading reports, paper notes, or source-summary files as graph backbone nodes.

# Expert Deep Dive Style

Use this after the reading work is done.

This file governs how to write the report.

The reading workflow itself lives in [paper-reading-protocol.md](paper-reading-protocol.md).

## Core Standard

Write like a senior researcher or staff-level engineer who has actually read the paper carefully and can teach it clearly.

The report should feel:

- technically rigorous
- calm and precise
- easy to follow
- detail-rich without turning into noise

## Default Language Behavior

Follow the user's language preference.

Rules:

- if the user clearly prefers Chinese, write in Chinese
- if the user clearly prefers English, write in English
- if the user explicitly asks for both, create two separate files with mutual links

Do not default to bilingual output.

If writing in Chinese, technical terms may remain in English when that improves precision.

## Where To Save

Deep reading reports belong in:

- `wiki/deep-dives/<slug>.md`
- or
- `wiki/deep-dives/<slug>.zh.md`
- `wiki/deep-dives/<slug>.en.md`

Do not save them under `wiki/sources/`.

## Tone

Aim for:

- expert
- explanatory
- measured
- intellectually honest

Avoid:

- hype
- vague praise
- blog fluff
- abstract restatement disguised as analysis

## Report Shape

The report should read like a guided expert walk-through of the paper.

Good reports usually open from the paper's starting tension:

- what problem is in the field
- why the standard approach is unsatisfying
- what bet this paper is making instead

Then move section by section through the paper's own logic.

## Recommended Structure

Unless the user asks otherwise, use this structure:

```markdown
# <Clear title>

一句话判断：这篇文章最核心的结论是什么。

## 论文从什么故事出发
Explain the field context and what tension the paper is entering.

## 这篇文章真正想解决的问题
State the exact technical problem, not just the marketing framing.

## 论文的核心主张
Summarize the main claim and the paper's research bet.

## 按章节精读
### 1. Introduction / Motivation
...

### 2. Method
...

### 3. Objective / Formulation
...

### 4. Experiments
...

### 5. Ablations / Appendix / Implementation
...

## 核心公式怎么理解
Use `$` and `$$` math and explain the variables and design choices.

## 实现细节与复现要点
List the details that actually matter for reproduction or fair comparison.

## 这篇文章是怎么证明自己的
Explain how the evidence chain supports the central claim.

## 最容易被误读的地方
...

## 局限与我会保留意见的地方
...

## 最终评价
State what the paper really established and what it did not.
```

## Writing Rules

- Prefer prose over bullets unless the content is inherently list-shaped.
- Explain the logic of the paper, not just its components.
- Keep the reader oriented: remind them why each section matters.
- When discussing experiments, always tie them back to the paper's thesis.
- When discussing formulas, explain both intuition and consequence.
- When discussing implementation, highlight the details that materially affect results.

## Formula Rules

Always format math using markdown math:

- inline math: `$x$`
- display math:

```markdown
$$
\mathcal{L} = \| \hat{s} - s \|_1
$$
```

Do not place formulas in code fences in the final report.

For each important formula, explain:

- what it is doing
- what each symbol means
- why the paper chose this form
- what would change if a different objective were used

## If Writing Two Files

For bilingual output, keep the two files aligned in logic and section order.

Chinese file header example:

```markdown
# <中文标题>

> English version: [[<slug>.en]]
```

English file header example:

```markdown
# <English title>

> 中文版：[[<slug>.zh]]
```

## Graph Hygiene

Deep-dives are reading artifacts, not graph backbone nodes.

They may reference concepts, methods, datasets, and source summaries, but should not be treated as the main conceptual graph.

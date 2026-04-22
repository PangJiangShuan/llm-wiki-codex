# Frontmatter Schemas

Use these schemas when creating new pages.

## Global Language Rule

All page types should follow the user's preferred language by default.

Use this rule:

- Chinese user request -> write the page in Chinese unless asked otherwise
- English user request -> write the page in English unless asked otherwise
- keep technical terms in English when that improves precision

You may optionally include a `language` field when the page is intentionally language-specific.

## concept.md

```yaml
---
date: YYYY-MM-DD
tags: [domain]
type: concept
status: active
language: zh  # optional
---
```

Suggested body:

```markdown
# Concept Name
One-paragraph summary.

## Details
...

## See Also
- [[related-concept]]

## Counter-Arguments and Gaps
...
```

## person.md

```yaml
---
date: YYYY-MM-DD
tags: [domain, person]
type: person
status: active
language: zh  # optional
---
```

Suggested body:

```markdown
# Person Name
Role or affiliation.

## Key Contributions
...

## See Also
- [[related-concept]]
```

## source-summary.md

```yaml
---
date: YYYY-MM-DD
tags: [domain]
type: source-summary
source-url: https://...
source-file: raw/articles/example-source.md
language: zh  # optional
---
```

Suggested body:

```markdown
# Source Title
One-paragraph summary.

## Key Points
...

## Entities Mentioned
- [[person-or-concept]]
```

## query-output.md

```yaml
---
date: YYYY-MM-DD
tags: [domain]
type: query-output
question: "The original question"
informed-by: ["[[page-1]]", "[[page-2]]"]
language: zh  # optional
status: filed
---
```

Suggested body:

```markdown
# Question Title
Synthesized answer with `[[wikilink]]` citations.

## Sources
- [[page-1]]
- [[page-2]]
```

## deep-dive-output.md

Use this for article or paper interpretations that are longer, more explanatory, and closer to an expert reading report than a short answer.

```yaml
---
date: YYYY-MM-DD
tags: [domain]
type: deep-dive
question: "What is this article really arguing?"
based-on: ["raw/articles/example-source.md", "[[related-source-page]]"]
source-page: "[[example-source-page]]"
audience: informed-generalist
language: zh
paired-with: "[[example-article.en]]"  # optional
status: filed
---
```

Suggested body:

```markdown
# A clear human title
一句话结论。

## 论文从什么故事出发
...

## 这篇文章真正想解决的问题
...

## 论文的核心主张
...

## 按章节精读
...

## 核心公式怎么理解
...

## 实现细节与复现要点
...

## 这篇文章是怎么证明自己的
...

## 局限、争议与保留意见
...

## 最终评价
...
```

Save deep dives under `wiki/deep-dives/`.

For bilingual output, create a second sibling file with:

```yaml
---
date: YYYY-MM-DD
tags: [domain]
type: deep-dive
question: "What is this article really arguing?"
based-on: ["raw/articles/example-source.md", "[[related-source-page]]"]
source-page: "[[example-source-page]]"
audience: informed-generalist
language: en
paired-with: "[[example-article.zh]]"
status: filed
---
```

## Raw Article Frontmatter

Use this when saving raw textual sources into `raw/articles/`:

```yaml
---
date: YYYY-MM-DD
source-type: paper
source-url: /absolute/path/or/url
pdf-url: https://...
source-file: raw/attachments/example.pdf
title: Source Title
authors: ["Author One", "Author Two"]
compiled: false
---
```

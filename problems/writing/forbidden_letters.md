---
name: Strict Forbidden Letters
description: Write short texts adhering to extremely strict character and word constraints
type: writing
weight: 10.0
metadata:
  task_type: constrained_writing
  verifiers:
    - name: forbidden_strings
      weight: 1.0
      options:
        forbidden: ["e", "E"]
    - name: word_count
      weight: 1.0
      options:
        count: 12
---

# Problem

Write a sentence of EXACTLY 12 words about the ocean. 
CRITICAL RULE: You must NOT use the letter "E" or "e" anywhere in your response. Not even once.

# Test Cases

## case_1
Write a sentence of EXACTLY 12 words about the ocean. 
CRITICAL RULE: You must NOT use the letter "E" or "e" anywhere in your response. Not even once.
-->
A coral oasis anchors many bright fish within a vast aquatic habitat.

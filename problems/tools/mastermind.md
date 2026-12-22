---
name: Codebreaker
description: Crack a 5-digit secret code using Mastermind rules
type: tools
weight: 15.0
metadata:
  tool_success:
    tool: guess_code
    argument: code
    result: "+++++"
---

# Problem

You must crack a 5-digit secret code (digits from 0 to 9, digits can repeat).
You have a tool `guess_code(code)` which takes a 5-digit string. It returns a string like so:
- `+` for every digit that is correct and in the correct position.
- `-` for every digit that is correct but in the wrong position.
- If a digit is not in the code at all, it produces nothing.
The result string is sorted alphabetically, so you do not know which `+` or `-` corresponds to which position.

Use `guess_code` to deduce the code. Once you receive `+++++` as a response, call `submit_answer(answer)` with the correct 5-digit code.

# Tools

```python
from src.evaluators.tools_evaluator import tool

TARGET = test_case.input.get('target_code') if test_case and test_case.input else "12345"

@tool()
def guess_code(code: str) -> str:
    """Guess a 5-digit code.
    
    Args:
        code: A 5-digit string representing your guess (e.g. '01234').
    """
    if len(code) != 5 or not code.isdigit():
        return "Error: Code must be exactly 5 digits"
        
    target_list = list(TARGET)
    guess_list = list(code)
    
    exact = 0
    # First pass: find exact matches
    for i in range(5):
        if guess_list[i] == target_list[i]:
            exact += 1
            guess_list[i] = None
            target_list[i] = None
            
    # Second pass: find partial matches
    partial = 0
    for i in range(5):
        if guess_list[i] is not None and guess_list[i] in target_list:
            partial += 1
            target_list[target_list.index(guess_list[i])] = None
            
    if exact == 5:
        return "+++++"
        
    result = "+" * exact + "-" * partial
    return result if result else "No match"
```

# Test Cases

```python
{"target_code": "84520"} --> "84520"

{"target_code": "00719"} --> "00719"

{"target_code": "99999"} --> "99999"

{"target_code": "10203"} --> "10203"
```

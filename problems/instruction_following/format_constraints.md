---
name: Format Constraints
description: Produce output in specific formats with strict structural requirements
type: qa
weight: 2
metadata:
  scoring: judge
  judge_threshold: 0.6
  judge_accuracy_threshold: 0.8
  judge_task: "Produce output in the exact requested format, meeting ALL structural and content constraints"
---

# Problem

Follow each formatting instruction precisely. Output only what is requested.

# Test Cases

## case_1
Write an acronym from the first letters of: Python Is The Highest Outstanding Notation. What does it spell?
-->
PITHON

## case_2
Write the numbers 1 through 5 in words, separated by commas, in reverse order.
-->
five, four, three, two, one

## case_3
Create a 3-item numbered list on one line, separated by semicolons. Each item must be a fruit, and each fruit name must have exactly 5 letters.
-->
1. Apple; 2. Grape; 3. Lemon
1. Mango; 2. Grape; 3. Lemon

## case_4
Write "HELLO" but replace each vowel with an asterisk (*).
-->
H*LL*

## case_5
Write the word "mirror" backwards, then capitalize only the first letter.
-->
Rorrim

## case_6
Take the first letter of each word: "Can Orangutans Dance Elegantly?" and write them together.
-->
CODE

## case_7
Write a sentence where every word starts with the letter "S".
-->
She sells seashells slowly
Some students study seriously
Six snakes slithered silently
Seven small snakes slither slowly.
Sally silently sliced several sandwiches.
Seven snakes slither slowly.
Sam sings.
Sam sings softly.
Sam sings sweetly.
Sarah sings softly.
Silly seals swim swiftly.
Silent stars shine softly.
Silly snakes slither slowly.
Silly snakes slither silently
Seven snakes slither silently.
Silly snakes slither silently.
Super snakes slither silently.
Sally sings sweet songs slowly.
Seven silly seals swim swiftly.
Sally sells seven shiny seashells.
Silly snakes slowly slither south.
Silly snakes silently slither past.
Silly snakes slither silently south.
Sally sells seven seashells silently.
Sally sells seashells somewhere sunny.
Silly snakes slither slowly southward.
Seven silly seals swam swiftly southward.
Seven slippery snakes silently slither somewhere.
Silly squirrels sometimes steal sweet strawberries.

## case_8
Write three words. The first must have 3 letters, the second 4 letters, the third 5 letters.
-->
cat book house
the fish seven
run fast light
dog tree plant
Cat door table
Cat bird house
cat runs happy
Cat fish apple
cat, bird, eagle
cat bird horse
cat book apple
cat book table
cat dogs apple
cat dogs horse
cat door apple
cat door house
cat fish horse
cat fish tiger
cat frog horse
cat love house
cat tree apple
cat tree house
red blue green
cat, bird, apple
cat, bird, horse
cat, tree, house

## case_9
Take the word "computation" and write only the consonants, in order.
-->
cmpttn

## case_10
Write a sentence using exactly 8 words where no word is repeated.
-->
The quick brown fox jumps over lazy dogs
She went to buy some fresh red apples
I love reading books about science and nature
The quick brown fox jumps over a log.
I saw a cat run by the dog.
I saw a cat sit on the mat.
A small bird flew over the tall tree.
The quick brown fox jumps over lazy dog
The quick brown fox jumps over lazy dog.
I love eating fresh pizza with close friends.
I love eating fresh apples every sunny morning.
I enjoy walking through quiet parks every morning.
She reads interesting books every quiet morning happily.
Yesterday my brother bought eight colorful balloons downtown.
Curious travelers explored ancient ruins beneath distant stars.

## case_11
Write the digits of 2^10 separated by spaces.
-->
1 0 2 4

## case_12
Write a 3-word phrase where the number of letters in each word increases by one (e.g., 3-4-5 letters).
-->
big fish trees
the four words
hot cold water
red blue green
run fast catch
cat dogs tiger
She eats bread
The blue house
one good thing
a, be, cat
I go now
I am sad
I am Sam
big blue house
big blue ocean
big blue truck
big blue whale
big fish story
red fish swims
red wine glass
run fast today
The blue ocean
the blue ocean
The calm ocean
the door house
the good times
the lazy horse

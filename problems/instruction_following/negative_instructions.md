---
name: Negative Instructions
description: Follow instructions that tell you NOT to do something — testing inhibitory control
type: qa
weight: 2
metadata:
  scoring: judge
  judge_threshold: 0.6
  judge_accuracy_threshold: 0.8
  judge_task: "Follow instructions precisely, especially negative constraints (things NOT to do or include)"
---

# Problem

Follow each instruction precisely. Pay close attention to what you should NOT include.

# Test Cases

## case_1
Name exactly 4 colors in alphabetical order that do NOT start with "B" or "R".
-->
Green, Orange, Purple, Yellow
Crimson, Green, Indigo, Orange
Cyan, Gold, Pink, Teal
Aqua, Cyan, Gold, Green
Cyan, gold, green, pink
Aqua, Cyan, Gold, Indigo
amber, cyan, gold, indigo
Amber, Cyan, Green, Indigo
amber, cyan, green, indigo
Azure, Cyan, Green, Indigo
Cyan, Gold, Indigo, Yellow
Gold, Green, Orange, Violet
gold, green, orange, yellow
Gray, Green, Orange, Yellow
amber, green, indigo, violet
Amber, Green, Orange, Violet
Amber, Green, Orange, Yellow
Cyan, Gold, Indigo, Lavender

## case_2
Write exactly 7 words about food without using the letter "e".
-->
Hot pasta with basil warms my soul
Hot crispy bacon with toast is good
Hot crispy corn and soft salty tofu

## case_3
List exactly 4 animals that are NOT mammals. Do not use any animal starting with "S".
-->
Eagle, Frog, Parrot, Turtle
Ant, Cod, Frog, Owl
Ant, cod, frog, owl
Ant, Crab, Frog, Trout
Ant, Frog, Octopus, Trout
Cobra, Eagle, Frog, Lizard
Eagle, Frog, Lizard, Trout
Eagle, Frog, Trout, Lizard
Ant, Crocodile, Frog, Turtle
frog, lizard, turtle, parrot
eagle, frog, goldfish, turtle
Crocodile, Eagle, Frog, Lizard
eagle, frog, crocodile, octopus
eagle, frog, crocodile, penguin
chicken, crocodile, frog, lizard

## case_4
Write exactly 7 words without using "the" or the letter "a".
-->
I enjoy spicy soup during cold nights
I see big red truck go by
I love your big red toy box
I like to run in green forest
We try to cook fish for dinner
I like to cook fresh corn soup.
Dogs run in fresh snow with joy.
I will not use this letter here.
We see birds fly over high hills
Do not write your own silly story
Dogs run quickly by big woods now
Old dogs sit in dim rooms nightly.
We will cook fresh fish for dinner
Tiny birds sing softly in lush trees.
Big dogs run quickly over green hills.
Soft birds sing sweet songs in spring.
Birds fly high over quiet hills tonight
Birds fly high over quiet rolling hills.
cold winter night brings frost to ground
Cold winter nights bring frost to ground
Old dogs run swiftly through thick snow.
Dogs run quickly through sunny fields now
We enjoy music during quiet evening hours
Dogs run quickly through sunny green fields
Dogs run quickly through sunny morning fields

## case_5
Name a country in Europe that does NOT border the sea and does NOT contain the letter "a".
-->
Luxembourg
Czech Republic
Liechtenstein

## case_6
Write a question that does NOT start with "What", "How", or "Why" and does NOT contain the word "you".
-->
Can this process finish before noon?
Who won?
Is it cold?
Is snow cold?
Do dogs dream?
Is dinner ready?
Is it cold today?
Is it cold outside?
Is it raining today?
Does it rain often here?
Do birds fly south in winter?
Is it going to snow tomorrow?
Where do birds fly in winter?
Where is the nearest library?

## case_7
List exactly 5 fruits that are NOT citrus fruits in alphabetical order.
-->
Apple, Banana, Grape, Mango, Pear
Apple, Banana, Cherry, Fig, Grape
apple, banana, grape, kiwi, mango
Apple, banana, cherry, grape, pear
Apple, Banana, Cherry, Mango, Pear
Apple, Banana, Grape, Mango, Peach
apple, banana, grape, mango, peach
Apple, Banana, Cherry, Grape, Mango
Apple, banana, cherry, grape, mango
Apple, Banana, Blueberry, Cherry, Grape
apple, banana, blueberry, cherry, grape

## case_8
Write a sentence about weather without using "rain", "sun", "cloud", or "wind".
-->
Fog drifted slowly across icy roads.
# metadata: {"constraints": {"sentence_count": 1, "forbidden_words": ["rain", "sun", "cloud", "wind"], "topic_words": ["air", "breeze", "cold", "fog", "frost", "heat", "hot", "ice", "icy", "mist", "sky", "skies", "snow", "snows", "snowed", "snowing", "storm", "temperature", "warm", "warmth", "weather"]}}

## case_9
Name exactly 4 programming languages in alphabetical order that do NOT start with "P", "J", or "C".
-->
Go, Haskell, Ruby, Swift
Go, Lua, Ruby, Rust
Ada, Go, Rust, Swift
Ada, Dart, Fortran, Go
Go, Haskell, Ruby, Rust
Go, Kotlin, Ruby, Swift
Go, Kotlin, Rust, Swift
Ada, BASIC, Dart, Elixir
Ada, Basic, Dart, Fortran
Ada, Fortran, Go, Haskell
Dart, Go, Haskell, Kotlin
Go, Haskell, Kotlin, Ruby
Go, Haskell, Kotlin, Rust

## case_10
Write exactly 8 words without using the letters "a" or "e".
-->
Bright fog rolls in; dim hills look soft
Bright birds drift softly through misty midnight sky.
# metadata: {"constraints": {"word_count": 8, "forbidden_strings": ["a", "e"]}}

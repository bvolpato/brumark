---
name: Constraint Following
description: Follow precise multi-constraint instructions
type: qa
weight: 2
metadata:
  scoring: judge
  judge_threshold: 0.6
  judge_accuracy_threshold: 0.8
  judge_task: "Follow instructions precisely, meeting ALL specified constraints (word count, format, content requirements)"
---

# Problem

Follow each instruction precisely. Every constraint must be met.

# Test Cases

## case_1
Write exactly 6 words. Start with "Ocean" and end with "calmly".
-->
Ocean currents guide small boats calmly
# metadata: {"constraints": {"word_count": 6, "required_prefix": "Ocean", "required_suffix": "calmly"}}

## case_2
List exactly 4 colors that start with B in reverse alphabetical order. Separate them with semicolons.
-->
Brown; Blue; Black; Beige
Burgundy;Brown;Bronze;Black
Brown;Bronze;Blue;Black
Burgundy;Brown;Blue;Black
burgundy;brown;blue;black
Brown; Bronze; Blue; Black
Burgundy; Brown; Blue; Beige
burgundy; brown; blue; beige
Burgundy; Brown; Blue; Black
burgundy; brown; bronze; blue

## case_3
Write one 6-letter word that starts with "z", ends with "h", and has no repeated letters.
-->
zenith
zibeth
zoanth

## case_4
Name exactly 4 countries in Europe in alphabetical order. Separate them with ` / `.
-->
Austria / France / Poland / Spain
France / Italy / Malta / Spain
Italy / Malta / Spain / Sweden
France / Germany / Italy / Spain
Belgium / France / Germany / Italy
Austria / Belgium / Denmark / France
Austria / Belgium / France / Germany
Albania / Andorra / Austria / Belarus
Albania / Andorra / Austria / Belgium
Albania / Austria / Belarus / Belgium
Albania / Austria / Belgium / Croatia
Albania / Belgium / Croatia / Denmark
Austria / Belgium / Croatia / Denmark
Albania / Austria / Belgium / Bulgaria

## case_5
Give one 5-letter word that starts with "s", ends with "p", contains "a", and has no repeated letters.
-->
stamp
scalp
scamp
scrap
sharp
Swamp

## case_6
Write exactly 3 sentences. First must be a question, second an exclamation, third a statement.
-->
Can birds swim? Some certainly can! Penguins prove it.
Why? Wow! Done.
Ready? Go! I ran.
Ready? Great! Done.
Can you help? Wow! I agree.
Why wait? Amazing! I agree.
Are you ready? Go! We begin.
Are we set? Great! This works.
Did we win? We won! I am happy.
Are you ready? Go! We are ready.
Are you ready? Great! We begin now.
Are you ready? Amazing! We begin now.
How are you? That's great! I am fine.
What is this? Amazing! It works well.
What time is it? Look out! It is late.
Are you ready? Fantastic! We begin now.
Are you ready? Let's go! We are leaving.
How are you? What a surprise! I am fine.
Is it raining? How wonderful! I am home.
Is it raining? What a day! The sun shines.
Are you coming? Come quickly! We will wait.
Are you ready? That is amazing! I am happy.
Are you ready? Let's go! The journey begins now.
Is it raining? What a storm! I will stay inside.
Is this correct? What a day! The sun is shining.
What time is it? Hurry up! The train is leaving.
Is it raining? What a storm! The streets are wet.
How are you today? What a surprise! I am fine now.
Are you coming? I am so excited! We will meet soon.
Is it raining? What a storm! The garden is flooded.
What time is it? How wonderful! The sun is shining.
How are you today? I am thrilled! We will meet soon.
Is this correct? What a great day! The sun is shining.
Are you ready? What a wonderful day! We should proceed.
Is it raining today? What a storm! The streets are wet.
What time is it? How exciting this is! The sky is blue.
Did you see that? What a shot! The crowd cheered loudly.
Are you coming today? I am so excited! We will meet soon.
Where did you go? What a surprise! I waited here all day.
Where is the book? What a mess! The book is on the table.
Are you ready? What a wonderful day! I will meet you later.
How are you today? What a lovely morning! The sun is shining.
Are you ready? What a beautiful day! I will meet you tomorrow.
Where are you going? Stop that immediately! The sun is shining.
Is it raining today? What a storm this is! The garden looks green now.
Did you see the sunrise? It was stunning! I hope tomorrow brings another.
Where did you go? What a wonderful surprise! I finished the report today.

## case_7
List exactly 5 animals in reverse alphabetical order. Separate them with semicolons.
-->
Zebra; Wolf; Tiger; Snake; Otter
zebra;yak;wolf;tiger;bear
zebra;yak;wolf;tiger;cat
Yak;Rat;Pig;Dog;Cat
yak;rat;pig;dog;cat
Zebra;Yak;Wolf;Tiger;Lion
Zebra;Yak;Wolf;Tiger;Shark
Zebra; Tiger; Pig; Dog; Cat
Zebra;Tiger;Snake;Rabbit;Pig
Zebra; Yak; Tiger; Lion; Bear
Zebra; Yak; Wolf; Tiger; Lion
zebra;wolf;tiger;snake;rabbit
zebra;yak;wolf;tiger;antelope
Zebra; Tiger; Lion; Horse; Cat
Zebra; Yak; Wolf; Tiger; Snake
Zebra; Tiger; Monkey; Lion; Bear
Zebra; Yak; Tiger; Shark; Rabbit
Tiger; Snake; Rabbit; Panda; Lion
Zebra; Tiger; Lion; Elephant; Cat
Zebra; Wolf; Tiger; Snake; Rabbit
zebra; wolf; tiger; snake; rabbit
zebra; yak; wolf; tiger; antelope
Zebra; Tiger; Lion; Elephant; Bear
Zebra; Tiger; Snake; Lion; Elephant
zebra; whale; tiger; lion; elephant

## case_8
Write exactly 7 words containing "17" and "cats". Do not use the letter "e".
-->
I saw 17 cats nap during lunch

## case_9
Give exactly 4 words that each have exactly 4 letters. Separate them with slashes.
-->
calm/wind/soft/rain
ball/desk/fish/lamp
bird/duck/fish/lion
bird/fish/frog/duck
Bird/Fish/Frog/Lion
bird/fish/lamp/sofa
bird/fish/tree/moon
blue/rain/wolf/seed
book/desk/lamp/door
book/desk/lamp/sofa
book/door/fish/game
book/fish/door/word
book/lamp/desk/star
book/lamp/tree/wind
book/page/word/list
book/tree/lamp/desk
book/word/time/star
fast/slow/moon/star
fast/slow/wind/moon
lamp/book/frog/star
lion/farm/seed/bolt
lion/mesa/pear/frog
lion/wolf/bear/frog
lion/wolf/bird/frog
love/kind/blue/star
mint/rock/star/moon
moon/star/fish/tree
moon/star/leaf/wind
moon/star/tree/pond
moon/star/wind/rain
tree/book/lamp/door
Tree/Book/Lamp/Fish
tree/book/lamp/fish
walk/talk/play/stay
word/that/four/each
word/time/cold/lamp

## case_10
Write exactly 7 words where first and last words are the same, ignoring capitalization.
-->
Time moves slowly while clocks measure time
Hello world hello world hello world hello
Yes I think it is a yes
Go now if you want to go
Go if you must but just go
Now we go out and back now
Yes I will do it again yes
Cat is on the mat small cat
Love is all you need in love
Day after day I think about day
Home is where I always find home
Run fast and jump high today Run
Time flies fast when you see time
Time flies like an arrow but time
Hello my dear friend you are hello
the quick brown fox jumps over the
Time can pass but cannot stop time
Time flies when we talk about time
Dogs run fast and always love dogs.
Sun rises fast birds fly toward sun
Again we move through time and again
Echo birds fly over quiet hills echo
Loop birds dance in warm spring loop
Never say never and always try never
Time flies when clouds drift by time
Dreams carry us far beyond our dreams
Echo bright small calm soft warm echo
echo swift blue green red yellow echo
Hello world today is bright and hello
Time flies fast when having fun time.
Birds fly across vast skies near birds
Rain falls softly on quiet fields rain
Time flies fast when chasing lost time
Again birds fly across calm lakes again
Night falls slowly over the quiet night
Time passes slowly when you waste time.
Echo walks softly through quiet halls echo
Morning brings joy and peace today morning
This sentence has exactly seven words this
Echo bright stars dance softly tonight Echo
Echo moves through silent halls before echo

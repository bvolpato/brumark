---
name: Output Length Control
description: Generate outputs with exact length constraints (word count, sentence count, character count)
type: qa
weight: 2
metadata:
  scoring: judge
  judge_threshold: 0.6
  judge_accuracy_threshold: 0.8
  judge_task: "Generate output meeting ALL length constraints (exact word count, sentence count, or character count)"
---

# Problem

Follow each instruction precisely. Every length constraint must be met exactly.

# Test Cases

## case_1
Write exactly 11 words about a dog without using the letter "e".
-->
A loyal dog runs past sunny parks at dawn with joy
A dog can run fast and jump high all day now
My old dog plays with a ball all day long now
A small dog ran fast to catch ball in sun park
Big dog can run fast on soft dry grass all day
My dog can run fast and bark loud all day long
A big dog runs fast and jumps high all day long
My big dog runs fast on soft grass all day long
My pup runs and jumps with joy all day long now
A big brown dog runs fast and jumps high all day
A loyal dog runs fast, barks, and naps by my mat
A big brown dog ran fast down a long sunny trail.
A happy dog runs and jumps on soft grass all day.
My dog runs and jumps with joy all day long today
My brown dog runs fast and plays with his big ball
A small dog runs past tall grass with a ball today.
A big black dog jumps happily in park with ball today
A small dog runs fast, jumps high, and wags its tail.
A small brown dog runs fast through my big yard today.
My dog runs fast and barks loudly at all passing cars.
My pup runs fast and jumps high around big sunny yards
A small dog runs fast and barks loudly at passing cars.
A small dog runs through tall grass with its pal daily.
My dog runs fast, brings back a ball, and wags proudly.
A dog runs fast, wags its tail, and plays happily today.
A loyal dog runs fast, wags its tail, and barks happily.
Pup runs fast, full of joy, tail swaying in sunlit yard.
A loyal dog barks at night, guarding its family with joy.
My dog runs fast, wags, naps, plays, and follows my path.
A loyal dog runs fast, jumps high, always guarding its family.
My pup runs fast, playing, jumping, loving sunny parks daily wildly
# metadata: {"constraints": {"word_count": 11, "forbidden_strings": ["e"], "topic_words": ["dog", "dogs", "pup", "pups", "puppy", "hound", "hounds", "mutt", "mutts"]}}

## case_2
Write exactly 3 sentences about the ocean. Each sentence must contain exactly 4 words.
-->
Calm tides move inland. Bright fish swim below. Salt winds drift softly.
Waves roll toward shore. Salty winds carry mist. Deep currents shape life.
The ocean is vast. Waves crash so hard. Fish swim in water.
Ocean water is blue. Waves crash on shore. Fish swim in sea.
The ocean is vast. Waves crash on shore. Salt water fills it.
The ocean is vast. Waves crash on shores. It holds deep life.
The ocean is vast. Waves crash on shores. Fish swim in depths.
The ocean is vast. Waves crash on shores. Fish swim freely now.
The ocean is vast. Waves crash on shores. Deep blue water flows.
Ocean water is blue. Fish swim in ocean. Waves roll toward beach.
The ocean is blue. Waves crash on shore. Salt spray smells fresh.
The ocean is vast. Waves crash on shore. Life teems below surface.
The ocean is vast. Waves crash on shores. Salt water covers Earth.
Waves crash loudly now. Fish swim very deep. Sand feels quite warm.
Waves crash on shore. Salt fills the air. Deep waters hide secrets.
The ocean is vast. Waves crash on shores. Many creatures live there.
Waves crash on rocks. Salt fills the air. Deep currents move slowly.
Waves crash on shore. Fish swim below boats. Tides change every day.
Waves crash on rocks. Fish swim below surface. Water looks very blue.
Waves crash on rocks. Deep water hides secrets. Salt air smells fresh.
Ocean waves are huge. Salt water tastes bitter. Deep sea holds secrets.
Ocean waves roll ashore. Deep waters shelter fish. Tides rise and fall.
Waves crash against shore. Salt fills cool air. Dolphins swim far away.
Waves crash upon shore. Deep water hides life. Vast ocean inspires awe.
The ocean holds secrets. Waves crash on rocks. Salt water tastes bitter.
The ocean looks huge. Blue waves roll constantly. Salt water feels cold.
Waves crash upon shore. Blue water stretches wide. Fish swim deep below.
Ocean waves crash loudly. Fish swim in depths. Sailors respect its power.
Ocean waves crash loudly. Salt air smells fresh. Deep water hides secrets.
Waves crash at dawn. Blue tides shimmer softly. Deep currents move slowly.
Waves crash on rocks. Salt water tastes bitter. Deep currents move slowly.
Waves crash on shore. Salt water tastes bitter. Deep currents move slowly.
Waves crash upon shores. Deep waters hide mysteries. Salt air calms minds.
Ocean waves are powerful. Deep currents move slowly. Marine life is abundant.
Ocean waves crash loudly. Deep waters shelter fish. Salty breezes cool beaches.
Waves shimmer under sunlight. Fish swim through reefs. Tides pull ancient sand.
Ocean waves crash loudly. Deep currents flow silently. Coral reefs shelter fish.
Waves crash endlessly loudly. Salt stings tired skin. Sunlight dances upon water.
Ocean waves crash ashore. Deep waters shelter fish. Salty currents flow endlessly.
Ocean waves crash softly. Tides pull moonlight ashore. Fish dart through currents.
Waves crash loudly today. Blue water stretches endlessly. Fish swim beneath waves.
Ocean waves shimmer softly. Salt winds drift endlessly. Blue depths hide mysteries.
Ocean waves crash loudly. Saltwater supports diverse life. Deep currents flow silently.
Ocean waves softly crash. Moonlit tides move quietly. Distant dolphins breach gracefully.
Ocean waves crash loudly. Saltwater shelters countless creatures. Tides follow lunar cycles.

## case_3
Write one 8-letter word that means "happy".
-->
cheerful
ecstatic

## case_4
List exactly 6 prime numbers greater than 20 and less than 60 in ascending order. Separate them with ` / `.
-->
23 / 29 / 31 / 37 / 41 / 43

## case_5
Write a 5-word sentence where every word starts with "s".
-->
Soft summer storms sweep silently.
Silly snakes slide silently southward.
Sam sings six silly songs.
Sally saw seven small seals.
Small stars shine so softly.
Sam sells seven small shells.
Sam swiftly sang seven songs.
Seven silly seals swim south.
Seven small swans swim south.
Silly seals sing sweet songs.
Sam sells small silver spoons.
Sam silently sang seven songs.
Sally sings sweet songs softly.
silly seals swim swiftly south.
Sally sells seven silver spoons.
silly seals swim slowly seaward.
Six silly snakes slither slowly.
Sally sells seashells so swiftly.
Silent stars softly soothe souls.
Sally sells seven shiny seashells.
Silent snow slowly settles softly.
Silly snakes slither slowly south.
Silent snakes slither south slowly.
Silly snakes slither south swiftly.
Sunny seas soothe sleeping sailors.
Sally swiftly sells shiny seashells.
Seven silly snakes slither silently.
Seven sleepy students study science.
Silent swans swim swiftly southward.
Silly snakes slither silently south.
Silly squirrels swiftly steal seeds.
silent snakes silently slither south.
Silly snakes slither slowly sideways.
Silly snakes slither slowly southward.
Silly snakes silently slither sideways.
Silly snakes slither silently sideways.
Super students study science seriously.
Sally sells seashells swiftly sometimes.

## case_6
Name exactly 5 planets in alphabetical order. Separate them with semicolons.
-->
Earth; Jupiter; Mars; Mercury; Neptune
Earth; Jupiter; Mars; Mercury; Venus

## case_7
Write exactly one paragraph containing 4 sentences about rain.
-->
Rain taps the roof. Gutters carry water away. Gardens drink deeply. Streets shine afterward.
Rain taps softly on windows. Clouds darken the afternoon sky. Puddles gather along quiet streets. Gardens drink the fresh water.
Rain falls. Puddles form. Gardens grow. Streets glisten.
Rain falls softly. It fills rivers. Plants absorb it. Puddles reflect skies.
Rain falls from clouds. It waters plants. It can be heavy. Sometimes it storms.
Rain falls softly. It cools the air. Puddles brighten streets. Gardens drink deeply.
Rain falls from clouds. It waters the plants. People use umbrellas. Rain can be heavy.
Rain taps rooftops. Clouds gather above. Earth drinks slowly. Streets shine afterward.
Rain falls softly. It nourishes plants. Raindrops tap windows. Puddles cover sidewalks.
Rain falls from clouds. It waters the earth. Puddles form on roads. Children splash outside.
Rain falls from clouds. It waters the earth. Puddles form on ground. Rainbows sometimes appear.
Rain falls from the clouds. It waters the plants. People use umbrellas. The ground becomes wet.
Rain falls from the sky. It waters the rivers. It makes the grass green. It drums softly on roofs.
Rain falls softly. Umbrellas open overhead. Streets gleam after showers. Gardens breathe and bloom.
Rain falls from clouds. It nourishes thirsty plants. Puddles gather on sidewalks. Fresh air follows showers.
Rain falls from dark clouds. It waters the dry earth. Children laugh in puddles. The storm soon passes away.
Rain is essential for life. It fills rivers and lakes. Animals drink the water. Crops need regular rainfall.
Rain taps softly on windows. Puddles gather along quiet streets. Plants lift their leaves. The air feels clean.
Rain falls gently from clouds. It helps plants grow tall. Animals seek shelter quickly. Puddles form on streets.
Rain falls softly tonight. Droplets gather on windows. Puddles form along sidewalks. The rain nourishes gardens.
Rain taps softly on roofs. Gray clouds drift overhead. Puddles spread across streets. Gardens drink the cool water.
Rain falls softly on roofs. Puddles form in quiet streets. Plants drink the fresh water. Clouds drift away after storms.
Rain falls from clouds. It waters plants and fills rivers. People use umbrellas to stay dry. Rain can be gentle or heavy.
Rain falls softly on rooftops. Puddles form in quiet streets. Plants drink the fresh water. Clouds drift away afterwards.
Rain falls from dark clouds. The drops nourish the earth. Children splash in puddles happily. Soon the sun returns brightly.
Rain taps gently on rooftops. Gray clouds gather silently above. Puddles form in quiet streets. The air smells fresh afterward.
Rain falls softly on rooftops. Puddles form along empty streets. Trees sway under gray skies. Flowers bloom after steady showers.
Rain taps gently on rooftops. It brings cool freshness to air. Children splash in puddles with joy. Gray skies promise calm renewal.
Rain falls softly on the roof. Puddles form along quiet streets. The air smells fresh and clean. Children splash happily in the storm.
Rain falls from dark clouds. It waters the thirsty ground below. Children love to splash in puddles. Afterward, a rainbow often appears.
Rain falls gently from gray clouds. It nourishes the thirsty earth below. Puddles form on quiet streets. The air smells fresh afterward.
Rain falls from gray clouds above. It soaks the thirsty ground quickly. Plants grow taller after each storm. People stay indoors until it stops.
Rain falls gently from gray clouds. Plants grow taller after each shower. Children play in puddles happily. Rainbows form when sunlight returns.
Rain falls gently on the roof. The streets glisten with fresh puddles. Children splash happily in the water. After the storm, a rainbow appears.
Rain falls softly on the rooftops. It nourishes the thirsty earth below. Puddles form along the quiet streets. Everything smells fresh when it ends.
Rain falls softly on the rooftops. It nourishes gardens and fills rivers. The sound of rain calms many people. After the storm, the air smells fresh.
Rain falls softly on the rooftops. It nourishes the gardens and fields. The streets glisten under gray skies. Afterward, the air smells fresh and clean.
Rain falls gently on quiet streets. It cools the air and feeds the soil. Puddles mirror clouds as children hurry home. Afterward, the world smells fresh and clean.
Rain fell softly on the quiet town. The streets glistened under gray skies. People hurried along with umbrellas held high. By evening, the clouds finally drifted away.
Rain taps gently against the windowpane. Puddles gather along the quiet street. Children splash through them, laughing loudly. Afterward, the air smells fresh and clean.
Rain fell softly through the gray afternoon. Puddles gathered along the quiet street. Children watched the drops from warm windows. By evening the clouds finally drifted away.
Rain begins with a soft tapping on the window. Streets darken as puddles spread across the pavement. The air turns cool and smells of wet earth. When the clouds finally part, everything looks washed and new.
Rain began falling softly after the long dry afternoon. Puddles spread across the warm pavement and cooled it. Children laughed while chasing drops beneath the gray clouds. By evening the storm faded into a quiet drizzle.
Rain arrived softly after a long, dry week. It tapped against the windows and gathered in shallow pools along the street. Gardens drank deeply, and the dusty air turned clean and cool. By evening the clouds thinned, leaving the whole neighborhood bright and washed.

## case_8
Write exactly 12 words about technology. Do not repeat any word.
-->
Modern tools connect distant teams while secure systems process data quickly worldwide
Technology transforms communication, automates tasks, expands knowledge, and connects global communities daily.
Modern computers process data faster than any human mind ever could today.
Modern computers and phones use advanced chips for fast data processing always.
Smart devices connect people, process data, and improve our daily life quickly.
Computers and phones enable rapid data sharing worldwide via internet networks today.
Smart devices connect people, sharing data quickly across vast digital networks today.
Modern computers process data quickly using advanced chips and software programs today.
Computer phone internet software hardware network data cloud robot algorithm chip sensor
Modern computers process data quickly using advanced silicon chips and software programs.
Modern technology helps people communicate instantly across the entire globe easily today
Technology connects people through devices and requires careful attention for new skills.
Computers connect people globally, transforming how we work, learn, and communicate daily.
Modern technology helps people learn, work, communicate, create, explore, heal, and thrive.
Technology rapidly transforms how people communicate, work, learn, and play together daily.
Technology shapes modern life, connecting people through fast networks and clever machines.
Computers connect people across continents, transforming how we work, learn, and communicate.
Robots compute data while networks connect devices through satellites, sensors, code, algorithms.
Computers phones robots software transform communication learning work life daily globally rapidly
Modern devices connect people, automate tasks, store data, accelerate learning, inspire innovation.
Modern technology connects people worldwide through innovative tools and powerful digital networks.
Technology connects people, transforms work, creates data, solves problems, drives innovation daily.
Technology connects people, automates tasks, stores data, analyzes patterns, and inspires innovation.
Computers connect people, phones simplify tasks, algorithms learn quickly, innovation shapes tomorrow.
Technology empowers users, automates tasks, stores data, enables research, drives innovation globally.
Modern devices connect people globally, transforming communication, work, education, health, daily life.
Modern technology connects distant people, simplifies tasks, improves healthcare, and inspires innovation.
Technology transforms lives, connecting people through fast networks, powerful devices, endless innovation.
Modern technology connects people worldwide through smartphones, computers, and innovative digital networks.
Technology connects people, accelerates discovery, simplifies tasks, and transforms daily human experiences.
Modern technology connects people globally through smartphones, computers, networks, and innovative software.
Technology connects people worldwide through innovative devices, powerful networks, and intelligent software.
Computers connect people globally through innovative software transforming communication daily worldwide instantly

## case_9
Give exactly 4 reasons to exercise. Each reason must contain exactly 3 words. Separate reasons with semicolons.
-->
Builds muscle strength; Improves heart health; Reduces daily stress; Supports restful sleep
It builds strength; It boosts mood; It improves sleep; It burns calories.
Improves heart health; Builds muscle strength; Boosts your mood; Aids weight loss
Builds strong muscles; Improves heart health; Boosts mood energy; Helps better sleep
Build strong muscles;Boost mental health;Improve heart function;Increase daily energy
Improve heart health; Build muscle strength; Reduce daily stress; Boost energy levels
Improve heart health; Build strong muscles; Boost mental mood; Increase energy levels
Improves heart health; Boosts your mood; Builds muscle strength; Reduces daily stress
Improves heart health; Reduces daily stress; Builds muscle strength; Boosts your mood
Build stronger muscles; Boost mental mood; Improve heart health; Increase daily energy
builds muscle strength; boosts mental health; aids weight loss; improves sleep quality
Improves heart health; Boosts your mood; Builds strong muscles; Increases energy levels
Improves heart health; Builds muscle strength; Boosts mental mood; Burns extra calories
Build stronger muscles; Improve heart health; Boost daily energy; Reduce stress quickly.
Builds strong muscles; Boosts mood daily; Improves heart health; Increases energy levels
Builds strong muscles; Improves heart health; Boosts energy levels; Reduces daily stress
Improves heart health; Boosts daily energy; Builds strong muscles; Reduces stress levels
Improves heart health; Boosts your mood; Builds muscle strength; Increases energy levels
Builds strong muscles; Improves heart health; Boosts mental mood; Increases energy levels
Improves heart health; Builds muscle strength; Boosts daily energy; Reduces stress levels
Builds muscle strength; Improves heart health; Boosts mental mood; Increases energy levels
Builds stronger muscles; Boosts mental mood; Improves heart health; Increases daily energy
Improves heart health; Builds muscle strength; Boosts mental mood; Increases energy levels
Builds strong muscles; Improves heart health; Reduces stress levels; Increases energy daily
Improve heart health; Build muscle strength; Boost mental wellbeing; Increase energy levels
Boosts mental health; Strengthens heart muscles; Burns excess calories; Improves sleep quality
Boosts mental health; Strengthens heart muscles; Increases energy levels; Improves sleep quality

## case_10
Write an 8-word story.
-->
Storms passed; lights returned; neighbors shared warm soup.
At dawn, robots found flowers growing beneath Mars.
The quick brown fox jumps over lazy dog
The dog ran fast through the dark forest.
The cat sat on the mat then left.
Cat sat on mat then slept all day.
A boy found gold under old oak tree.
She found a key and opened the door.
The dog ran away but came back home.
Once upon a time a dog barked loudly.
A lost cat found home after many days.
A lost puppy found his way home today.
The dog found a big hidden bone today.
She found the key and freed her brother.
She left, but the porch light stayed on.
A cat slept, woke, ate, then slept again.
A small cat found a hidden treasure today.
She left home, found hope, built new life.
She left the door open; he never returned.
A little girl lost her favorite doll today.
She opened the door and found herself home.
She opened the door; nobody was ever there.
Boy found magic lamp. Genie granted his wish.
Lost stars guided her home before dawn broke.
She opened the door; nobody was there, again.
The lost dog found home before sunset arrived.
A cat climbed, then calmly watched rain sparkle.
He woke late, missed breakfast, yet still smiled.
Lost stars guided her safely home before sunrise.
Dawn arrived, and the cat quietly stole breakfast.
She opened the letter and finally started running.
Boy found lost key, unlocked hidden treasure chest.
He lost everything, then found her waiting outside.
She planted hope and harvested a brighter tomorrow.
Lost key found. Door opened. Treasure waited inside.
She left, but lighthouse kept shining alone nightly.
Moonlit kittens found treasure beneath the old porch.
Lost dog returned, tail wagging, hearts healed forever.
She opened the letter and finally understood everything.
Lonely robot found friendship in unexpected places today.
She planted hope; spring brought flowers and forgiveness.
She planted seeds; years later, her grandchildren feasted.

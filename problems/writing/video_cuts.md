---
name: Video Text Segmentation
description: Split book text into video segments with proper pacing
type: writing
metadata:
  task_type: video_cuts
  verifiers:
    - name: segment_count
      weight: 1.0
      options:
        delimiter: "~~~ cut ~~~"
        count: 4
    - name: segment_size_ratio
      weight: 1.0
      options:
        delimiter: "~~~ cut ~~~"
        pattern: bookend-small
        tolerance: 0.4
    - name: content_preserved
      weight: 0.5
      options:
        delimiter: "~~~ cut ~~~"
        ignore_whitespace: true
---

# Problem

Split the following book excerpt into 4 parts for a video narration. Use "~~~ cut ~~~" as the separator between parts.

The first and last parts should be shorter (good for intro and outro), while the middle two parts should be longer (main content).

Preserve all the original text - only add the separators.

Text to segment:

The old lighthouse stood on the rocky cliff, its paint peeling and windows cracked. For over a century, it had guided ships through the treacherous waters. The keeper, an elderly man named Thomas, climbed the spiral staircase each evening to light the great lamp. His footsteps echoed in the empty tower as he performed his sacred duty. The beam of light cut through the fog, a beacon of hope for sailors lost at sea. Night after night, storm after storm, the lighthouse never failed. Thomas knew every creak of the old building, every whisper of the wind through its walls. He had spent forty years here, watching the seasons change and the ships pass by. Now, as automation threatened his way of life, he wondered what would become of his beloved lighthouse.

# Solution

The old lighthouse stood on the rocky cliff, its paint peeling and windows cracked.

~~~ cut ~~~

For over a century, it had guided ships through the treacherous waters. The keeper, an elderly man named Thomas, climbed the spiral staircase each evening to light the great lamp. His footsteps echoed in the empty tower as he performed his sacred duty. The beam of light cut through the fog, a beacon of hope for sailors lost at sea.

~~~ cut ~~~

Night after night, storm after storm, the lighthouse never failed. Thomas knew every creak of the old building, every whisper of the wind through its walls. He had spent forty years here, watching the seasons change and the ships pass by.

~~~ cut ~~~

Now, as automation threatened his way of life, he wondered what would become of his beloved lighthouse.

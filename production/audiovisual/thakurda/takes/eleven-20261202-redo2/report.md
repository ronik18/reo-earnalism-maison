# ElevenLabs redo2 report (2026-12-02)

All 14 takes: generated once each (eleven_v3, 1 generation), flow credit_costs == char count, settled.

| take | status | credits | file | duration s | flow_id | session_id | generation_id |
|---|---|---|---|---|---|---|---|
| f01s004-t02 | generated+settled | 390 | audio/f01s004-t02.mp3 | 33.227755 | JDQxuwGhOUbGs9uilSD0 | fOIxt0wjSb7I8QSpfo5u | JMLkQLofLXc0DRV0vU9G |
| f01s008-t02 | generated+settled | 88 | audio/f01s008-t02.mp3 | 4.832653 | 0MdI1H41MBzITWkuZd1Z | MCtUaHMYsVtV1hZj0Lwl | IeqAOUxmAS2Qqjpi57jP |
| f01s009-t04 | generated+settled | 80 | audio/f01s009-t04.mp3 | 6.191020 | AiOeg9aRFivd2EOqKxhz | fBVF6ynJ0Fg17BaqSN80 | icU4Xhk7nu5B9gwduJ3M |
| f01s010-t09 | generated+settled | 362 | audio/f01s010-t09.mp3 | 27.794286 | DDyqQrit5ZbT7R7xltdE | qUKbIZGKbD60NUSUjyjr | NNyCgPYA7OoBNUpfZYGv |
| f01s011-t02 | generated+settled | 511 | audio/f01s011-t02.mp3 | 40.045714 | ZT3XZsKT3usteSqwM3TB | JI2nnYqowYvZmxu4d5FE | FmXDKwBIiLgS1VgsENcg |
| f01s013-t01 | generated+settled | 208 | audio/f01s013-t01.mp3 | 15.725714 | krcu2rZbpT0DgE8kGXcE | kS4J4a8FvK7IIfWpVPhq | zIcpP1Px86XtsJMvox2U |
| f01s016-t01 | generated+settled | 359 | audio/f01s016-t01.mp3 | 26.357551 | GCFoOpJChzVUFk4NiUs7 | PljVnz0YNs94W1A0DtA8 | b2zAOA6hUs9IiOf79wv5 |
| f01s016-t02 | generated+settled | 252 | audio/f01s016-t02.mp3 | 18.599184 | Tw2XOT7gYsnGXxYGOvEU | PglSsHauomqgGSqL91bh | eowExHEd1dGyyIehhIr6 |
| f01s018-t04 | generated+settled | 91 | audio/f01s018-t04.mp3 | 7.000816 | 0BjP1j0P77kUfKQ3oMKD | owVdHVGQHaXn7MhAR2Jh | LOPY0IuRs5oroOdFvPTt |
| f01s020-t02 | generated+settled | 27 | audio/f01s020-t02.mp3 | 3.160816 | fsOVznjvh311lcjPL84N | Q8KByui8a27vhmuyDQq1 | 9Npf6v7Vui9o1U2UMSpJ |
| f01s020-t03 | generated+settled | 393 | audio/f01s020-t03.mp3 | 28.682449 | EomG7AftxpcDE215bh1i | OKK8SwR1ip0gVO3Kghou | sOMuEQbmJ1eWApjKu5uI |
| f01s026-t03 | generated+settled | 177 | audio/f01s026-t03.mp3 | 14.680816 | NCQk8UuD9Oj58gSX2etZ | IsktDIv4ZiKBgNtdQKCt | dVTN7Y41Q4N1YF7SNLdS |
| f01s027-t01 | generated+settled | 345 | audio/f01s027-t01.mp3 | 30.589388 | 0vmGF4peQReXQaHOvwtS | BDDKH3RfnxWpFTV4g3kJ | LAfFy0qGsM8sOhzvFe0A |
| f01s028-t03 | generated+settled | 384 | audio/f01s028-t03.mp3 | 32.835918 | 4uKU6ahjcmQ8GhxqOBC5 | 6i23Vb7M7h6GesW1q8qj | G0QC0QWmknWvX0H5rzl7 |

Total settled credits: 3667 (limit 4500). Baseline 28051 -> expected 31718; account_get_usage read 31718 at 13:39 UTC (>3 min after last generation), 0.0% off. All settles used usage-after 31718.

## Anomalies
- Ledger flow-id typo: f01s010-t09 was settled with flow-id DDyqOBC5Qrit5ZbT7R7xltdE (my transcription error); the true flow id is DDyqQrit5ZbT7R7xltdE (see table). Credits, generation id, session id and audio are correct. Ledger needs a root-side correction.
- No failures, no releases, no retries.

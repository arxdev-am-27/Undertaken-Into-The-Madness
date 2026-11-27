# Undertaken: Into the Madness — Game Design Document

**Version:** 1.1 · **Narrative:** locked (inherited sin, no revenge mystery) · **Status:** Act I built
**Genre:** Third-person Gothic **souls-lite** action-RPG with roguelite night runs, an open-feeling city, and a taboo crime simulation
**Setting:** New Providence, Rhode Island (fictional), autumn 1898 → spring 1900
**Platforms:** Browser (desktop + mobile), Android APK (Capacitor)
**Camera / World / Look:** Over-the-shoulder third-person · Hub of connected locations · PS2-era retro 3D

---

## 1. High Concept

A foreign student from a fictional European kingdom is stranded in a decaying New England port after his parents die at sea. He arrives expecting a wealthy uncle. He finds a bankrupt funeral parlor instead. To pay his tuition at an elite medical college, he joins the trade the college quietly depends on: **resurrection**, the robbing of fresh graves for the anatomy tables. Each night of digging, fighting, and smuggling feeds a voice in his head, the Imp of the Perverse. That voice drives him toward acts he can't explain and may not have committed.

**Player fantasy:** By day, a promising young gentleman-scholar climbing New England society. By night, a body snatcher running an illicit business out of a funeral-home basement. He can't stop being either.

---

## 2. Design Pillars

1. **Two lives, one clock.** Day is student life and social standing. Night is crime. Every system serves the tension between them.
2. **Motivation the player believes.** Money, debt, family, and pride, not abstract evil. The player always knows *why* the next grave matters.
3. **Gothic psychological horror.** Poe's guilt, obsession, and the unreliable narrator. The game makes the player doubt what they saw.
4. **Mechanical brutality.** Heavy, desperate combat using 1898 tools.
5. **Industrial-age machinery.** Early motor carriages, steam, and electricity as tools, getaway vehicles, and progression.
6. **Compact and consequential.** A small city where crimes, rumors, and madness change the world.

---

## 3. Story

### 3.1 The Protagonist — Anselm Kovary

- **Age:** 20. **Origin:** The Kingdom of **Varenna**, a fictional kingdom on the Adriatic coast, with a Central European court of old houses, rigid class lines and opera-house politics, and a Mediterranean people. Capital: **Vesz**, a port city. (Real-world model: Fiume in the 1890s.) The Kovarys are Mediterranean light olive, never brown.
- **Family:** Only son of **Dr. Matthias Kovary**, a renowned surgeon and minor nobleman, and **Elisabet Kovary**. The family's standing rests on the father's medical reputation, not land. Home is a villa on the hill above Vesz.
- **Personality:** Proud, observant, quietly arrogant, homesick. Raised to believe a Kovary is a gentleman first. That belief becomes his weakness and his armor.
- **Skills at start:** Two years of anatomy at the University of Vesz, so he knows bodies and steady hands. No combat training, no money, imperfect English.

### 3.2 Inciting Incident — The Wreck of the *Aurelia*

In spring 1898 his parents sail for America aboard the liner **SS *Aurelia*** so his father can lecture at Ashcombe College. Elisabet makes the crossing a cruise, the trip they never took when they were young. The ship is lost in fog off the New England coast and few survive. A Boston salvage firm, **Merritt & Crane**, recovers the bodies with divers at a ruinous price, and paying it wipes out the family's savings. The firm keeps the rest of the salvage against the unpaid balance (see Mission 16).

**The *Aurelia* is a tragedy, not a murder.** Fog, a collision, bad luck. There is no killer to find. The Imp sometimes whispers that it was murder; the game never confirms it, and the story never turns into a revenge hunt.

### 3.3 Why He Can't Just Go Home (the "hole" closed)

1. **The Trust.** Dr. Kovary's will places the entire estate in trust. It is released only when Anselm earns a medical degree from his father's alma mater, **Ashcombe College of Medicine** in New Providence. Anselm believes it's his father's way of forcing a spoiled son to finish what he started. The truth is darker (see §3.4).
2. **The Creditors.** The villa's new east wing was built on a mortgage from the Adriatic Mercantile Bank. With the savings spent on the recovery and the funeral, payments stop, and within weeks the bank calls the note and the whole villa is forfeit. There is nothing to go home *to* except shame.
3. **The Name.** Varennese society whispers that the Kovarys died bankrupt and disgraced. Coming home with a degree, the inheritance, and high standing is the only way to restore the family name. This is the endgame goal.

### 3.4 The Kovary Secret (the spine of the story)

**This is a story of inherited sin, not a revenge mystery.** The question is never "who killed my father?" It is "what was my father, and am I becoming him?"

- **Matthias Kovary was a resurrectionist.** As an Ashcombe student in the 1870s, he robbed graves with his classmate **Silas Wren**, using his brother Tobias's new funeral parlor as cover.
- **He became the Masque Society's surgeon.** His celebrated surgical breakthroughs came from the Society's experiments, some of them on subjects who were not yet dead. The Kovary fortune and the family's standing in Vesz were built on Society money.
- **The mortgage that took the Vesz villa** was called in unusually fast because the lender is Society money. It's the Society calling its money back after his death. The player isn't told this in the prologue.
- **The trust clause** binding Anselm to Ashcombe is deliberately ambiguous. It might be guilt: a hope that his son would earn honestly what he never did. Or it might be a debt: Anselm promised to the Society as the next Kovary. The game never settles which.
- **The *Aurelia* cargo:** Matthias was bringing his old surgical notebooks back to New Providence, along with **two sealed letters**. One surrenders the notebooks to the Society; the other confesses everything to the press. **The game never reveals which he meant to send.** Both survive the wreck, and the player decides what to do with them.
- **The cellar at Kovar & Sons** still holds remains from Matthias's era, walled up twenty-five years ago. The family home in New Providence is literally built on the family's sin.

**What the Masque Society wants:** to hold the moment of death open, as in Poe's *The Facts in the Case of M. Valdemar*, where a mesmerized man is kept suspended between life and death. Their goal is mastery over death itself: eternal life for themselves, and proof that the soul can be caught. The perfect hearts, the moon-phase specimens and the asylum patient all serve this one aim. They are tempters and patrons, not murderers in a mystery. They don't need to kill Anselm. They want to employ him, exactly as they employed his father.

### 3.5 Uncle Tobias — The Lie

**Tobias Kovary** (anglicized as "Toby Kovar") emigrated twenty years ago. His letters home described a thriving business, a hill-top estate, and powerful friends. In truth:

- He owns **Kovar & Sons Funeral Parlor** in the Old Quarter. It is mortgaged twice, behind on rent, and losing customers to a modern rival.
- The "estate" on Blackwater Hill belongs to a client he once buried.
- He already spent the travel allowance the family lawyer wired for Anselm.
- To impress his nephew, he bought an **electric motor hearse** on credit. A repossession agent is circling.

**What Tobias really hides:** he knew what his brother did, sealed the cellar himself, and lived on Matthias's hush money until it stopped. His lies about wealth cover a bigger lie.

Tobias isn't a villain. He's a coward who lied for so long he believes it. His arc runs from liability through accomplice to either redemption or betrayal, depending on the player's choices.

**Title tie-in:** *Undertaken* works three ways: the uncle is an undertaker, Anselm has undertaken a degree he must finish, and the dead he digs up were supposed to stay undertaken. "The Undertaker" also becomes Anselm's street name in the resurrection trade.

### 3.6 Why Grave Robbing (the hook)

- Ashcombe's tuition is due **every term**, and a foreign student has no access to loans, scholarships, or credit.
- Ashcombe's anatomy department is chronically short of cadavers. The **Demonstrator of Anatomy, Dr. Silas Wren**, pays well for "fresh material" and asks no questions. He notices Anselm's skill on the first day of dissection.
- The funeral parlor provides everything a resurrectionist needs: obituaries before they're printed, a hearse that's never questioned, an embalming room, and a basement.
- **First choice of the game:** Wren makes the offer. The player can refuse, but the term bill arrives in three days.

### 3.7 The Imp of the Perverse

Anselm survived the grief, and something came with it. The **Imp** is a voice and later a figure: a pale, grinning double of Anselm. It appears after the first violent night. It urges him toward self-destructive acts: confessing, lingering at a crime scene, killing a witness who saw nothing.

Design rule: **the game never confirms whether the Imp is supernatural, psychological, or chemical.** Anselm's lab reagents, his sleeplessness, and the occult clients all offer competing explanations.

**The Imp drives choices, not just atmosphere.** In key missions it tempts self-sabotage with real costs: returning to a crime scene, leaving a clue for Hale, confessing to Clara, killing a witness who saw nothing. Giving in grants a short reward (Madness surge, Frenzy, Resolve) and a lasting cost (Evidence, Standing, relationships).

It is never a companion or a quest-giver. As Anselm learns his father's secret, the Imp increasingly speaks with Matthias's turns of phrase.

### 3.8 Antagonists and Key Cast

| Character | Role |
|---|---|
| **Dr. Silas Wren** | Anatomy demonstrator and first buyer. Matthias's old partner in the trade, the one who stayed. He recruits Anselm deliberately, repeating history. Not the villain: a mirror of what Anselm becomes. |
| **Inspector Cornelius Hale** | Constabulary detective. Methodical, devout, obsessed with the grave robberies. The human face of Suspicion. |
| **The Masque Society** | Blackwater Hill aristocrats chasing mastery over death. Patrons and tempters who employed Matthias and want Anselm. The primary antagonist organization. |
| **Moll Garrity** | Leader of a rival resurrection crew ("sack-'em-up men") at the docks. Rival, then possible ally. |
| **Clara Ashcombe** | Granddaughter of the college founder. Anselm's key to high society, and the person with most to lose if his secret surfaces. Standing hinges on her. |
| **The Ferryman** | Mysterious smuggler who moves goods (and bodies) by sea. |
| **The Imp** | Anselm's double. Narrator, tempter, possibly liar. |

### 3.9 Three-Act Structure

Each act equals roughly one academic term with a tuition deadline.

**ACT I — The Resurrectionist (Michaelmas Term, autumn 1898)**
Arrival, the lie revealed, the first grave, the first violence. Set up the funeral-parlor lab and hearse. Pay the first term. Hale opens an investigation. The Imp appears. *Ends:* a Masque Society intermediary offers several times the usual price for a specific heart.

**ACT II — The Imp of the Perverse (Lent Term, winter 1899)**
Society balls by day, Masque contracts by night. Smuggling at the docks, the Ashworth asylum, the Moll Garrity rivalry, the masquerade at Blackwater Hill. The Imp starts driving choices. *Ends:* Anselm finds his father's name in a Society ledger, as their **supplier and surgeon**, not their victim.

**ACT III — The Fall of the House of Kovary (Trinity Term, spring 1899 → 1900)**
Anselm learns who his father was, sees himself in Wren, finds the two letters, and faces Hale's inquiry and his final examinations. The family house gives up what it has buried. The final choice is made at the harbor where the *Aurelia* was lost.

### 3.10 Endings

All five endings are reached **only through the Act III finale**. Game overs during normal play (death, arrest, expulsion, failed missions) are never endings: they reload a save.

Your state at the finale (Standing, Madness, Evidence, relationships) decides which finale choices are offered. The choice you make decides the ending.

| Ending | What it means | How it's reached in the finale |
|---|---|---|
| **The Return** | He restores the name and carries the lie home. | Graduated, Standing high, Madness below Unstable. Burn the confession letter, keep the secret, and sail home to Vesz restored. |
| **The Undertaker** | He becomes his father. | Graduated. Stay in New Providence, take over Kovar & Sons and the trade, and walk the road Matthias and Wren walked. |
| **The Imp** | He confesses it all. | Madness at or above Unstable when the finale begins. Give in to the Imp and confess everything, his and his father's, in a Poe-style monologue. The player can't tell what really happened. |
| **The Gallows** | He pays for it. | Hale has enough Evidence, or the confession letter is in hand. **Choose** to surrender to Hale and take the blame, sparing Clara or Tobias. A deliberate tragic ending. |
| **The Heir** | He inherits the rot. | A strong relationship with the Society. Deliver the surrender letter and notebooks, take his father's seat, and continue the work. |

**Madness during normal play:** reaching 100 triggers Frenzy and a crash. It is never a game over and never triggers the Imp ending.

---

## 4. Core Loop — Day and Night

```
DAY (Student)                         NIGHT (Resurrectionist)
- Attend lectures / exams             - Choose a contract
- Read obituaries at the parlor  ───► - Prep tools, hearse, route
- Social calls (raise Standing)       - Infiltrate cemetery / site
- Shop, repair, research              - Dig, fight, or sneak
- Rest (lowers Madness)        ◄───── - Evade the law, deliver, get paid
                    TERM DEADLINE: pay tuition or lose everything
```

**Time model:** The **calendar** (day, phase, term) is separate from the real-time **simulation clock** inside a location. Moving around, fighting, and exploring a scene don't advance the calendar. Only explicit actions do:

| Action | Calendar cost |
|---|---|
| Attend lecture | 1 phase |
| Exam | 1 phase |
| Social visit | 1 phase |
| Research / lab work | 1 phase |
| Shop run (one district) | 1 phase |
| Night expedition | The Night phase |
| Sleep | Advance to Morning |

Skipping lectures frees time for money but lowers Grades.

**The clock face.** A clock runs in real time inside each phase, moving the sky, fog, lamps and moon. It stops just short of the phase's end and waits there: only an action ends a phase, so lectures and bills can't be missed by wandering.

**Study and exams.** Studying happens at the desk in Anselm's attic. The player's only choice at a paper is to answer. If Anselm studied since the last paper and is rested, every answer is right, for 16 Grades. If not, every answer is wrong, and he loses 8. Falling under the term's pass mark ends in expulsion and reloads a save.

**Jobs.** Money also comes from people who need something done. Each job is an errand on foot or a pickup with the hearse, paid on completion, and takes the rest of the phase. Tobias offers recovery jobs: debts owed to the firm, and corpses from residences and crime scenes. Dr. Wren and Moll Garrity offer their own. Jobs live in `jobs.json`, and more givers can be added there.

**Lessons.** There is no tutorial screen. Characters teach each thing once, when it first matters: Tobias the hearse, a conductor the streetcar, Dr. Wren classes and exams. On the first evening in the parlor Tobias explains the screen in a few lines (the hand, the ledger, the three gauges, the compass and clock) and hands Anselm a written card of every button, key and gauge with its icon. The card shows keys, touch buttons or controller buttons to match the device in use, and Settings opens it again under "How things work".

**Lectures.** Attending a lecture plays it as a short real-time cutscene in the anatomy theatre: students standing at the rails of the tiers, Dr. Wren at the table, and Anselm among them. Each day has its subject and three lines from Wren (`lectures.json`). The first morning has its own scene, which leads straight into the demonstration. A cutscene can always be skipped.

**Errands.** People Anselm meets can ask a favour outside the story (`errands.json`). The first is Edmund Pike, a second-year who faints at blood, on a bench on the college green by day: he pawned his surgeon father's instrument case at Marsh's Auction Rooms to pay the bursar. Redeeming it costs $2. He gives Anselm the amputation saw from it, which is how the saw is got; Pruitt's no longer stocks one. Meeting him and handing the case back each play a cutscene.

**Calendar as built after Mission 05.** The Lent fees ($70) are billed in advance, due on day 34. The term's exam opens on day 30. Sitting it is worth up to 16 Grades. Never sitting it costs 12 at the deadline.

**Game over conditions (souls-lite stakes):**

| Failure | Result |
|---|---|
| Tuition unpaid at the term deadline | Expelled → **game over** |
| Grades below passing at term's end | Expelled → **game over** |
| A mission fails (death, specimen lost or ruined, caught by the constables, deadline missed) | **Game over** |
| Arrested during play | **Game over** (separate from the Gallows ending, which is a finale choice) |

On game over, the player reloads a save. Autosaves happen at nightfall and after each completed night and mission step, so a failed mission costs that night, not the campaign.

**The term as built.** The first day is Monday, October 3, 1898. The Michaelmas bill is $40, due Saturday, day 6. Anselm starts with $7, and Wren pays about $30 for a sound, fresh body, so one good night covers it and a poor one doesn't. Being out all night leaves him tired, and sleeping it off costs the morning, which is the lecture. A second night without sleep raises Madness. Bodies spoil with every phase unless embalmed.

**Roguelite night runs:** each night expedition shuffles which graves are fresh, watchman patrol routes, weather and fog, rival crew presence, and the buyer's special request. Skills, tools, upgrades and relationships carry over permanently.

**Resource tension** (the reason the world feels real):

| Resource | Gained by | Spent on / Lost by |
|---|---|---|
| **Money** | Specimens, smuggling, theft | Tuition, tools, hearse, bribes, uncle's debts |
| **Grades** | Lectures, exams, lab study | Lost by skipping class |
| **Standing** | Social events, dress, Clara, reputation | Lost by scandal, rumors, being seen at night |
| **Madness** | Rises with violence, horror, sleeplessness | Lowered by rest, medicine, story events |
| **Suspicion** | Rises with evidence, witnesses, noise (per district) | Lowered by time, bribes, alibis |
| **Evidence** | Left at scenes, found by Hale | Removed only by destroying or recovering it |

No single resource can be maximized. A night of digging can pay tuition and cost the next morning's lecture. **Health and Stamina** are moment-to-moment combat resources, not campaign meters.

---

## 5. Gameplay Systems

### 5.1 Combat — Stamina-Based, Bloodborne-Inspired

**Identity:** The middle ground of Bloodborne, kept **deliberately simple**. Borrow the core ideas (commitment, stamina, dodging, stagger, rewarded aggression), with fewer buttons, no combos, and no move lists. Slower and more forgiving than Bloodborne. Anselm improves, but he never fights like a trained swordsman.

**Simplicity rule:** one light and one heavy attack per weapon, one dodge, one simple parry, one finisher type. If a mechanic needs a tutorial longer than one line, cut it.

**Souls-lite means harsh stakes, not complexity.** Controls stay simple, but failure is costly (see Game Over conditions in §4).

**Five principles:** Desperate · Weighty · Improvised · Ugly · Avoidable. Stealth, escape, bribery, and distraction are often smarter than fighting.

#### Actions

| Action | Function | Stamina (prototype values) |
|---|---|---|
| Light attack | Fast, low damage | 12 |
| Heavy attack | Slow, staggers | 25 |
| Dodge | A plain forward roll of 3 m, or a hop back of 2.7 m, with i-frames, recovery after | 18 |
| Sprint | Escape, reposition | 8 / sec |
| Block | Only with weapons that allow it | 8–15 per hit |
| Parry | Tap block just before a hit lands (blocking weapons only). Success staggers the enemy and opens a finisher. Miss and you take the full hit. | 10 |
| Finisher | Against staggered or knocked-down enemies | 10 |
| Interact | Environmental opportunities (topple a headstone, slam a crypt door) | varies |

- **Base stamina:** 100.
- **Regeneration:** fast while idle, slower while moving, paused briefly after attacks and dodges, slowed while blocking.
- **Exhausted state** at 0: no attacks, no dodge, sprint stops, block weakened. Lasts a short recovery delay. Dangerous, not a death sentence.

#### Rally (working name: "Resolve")

After taking damage, part of the lost health shows as recoverable for a short window. Landing hits in that window restores it, capped and proportional to damage dealt. The choice is to back off and recover stamina, or press in and win health back.

Narrative tie: violence makes Anselm feel in control. The Imp encourages it, and Resolve rises fastest when Madness is high.

#### Weapons

| Weapon | Identity | Light / Heavy stamina | Block? | Notes |
|---|---|---|---|---|
| **Grave shovel** (start) | Balanced blunt | Moderate / High | Yes | Good stagger. Also a digging tool. |
| Crowbar | Versatile blunt | Moderate / Mod-high | Partial | Opens crypts and doors |
| Mallet | Heavy impact | High / Very high | No | Huge stagger, short reach, slower dodge recovery |
| Bone knife | Fast blade | Low / Moderate | No | Aggressive chains, bleed, fast dodge recovery |
| Amputation saw | Brutal close range | Moderate / High | No | High damage, slow |
| Pepperbox pistol | Emergency ranged | — | — | Loud, slow reload, raises Suspicion. |
| Cheap .38 revolver | Reliable ranged | — | — | Scarce ammo, loud |
| Galvanic prod (late) | Experimental | — | — | Stun effects |
| Pneumatic spike (late) | Experimental | — | — | Powerful, must be pressurized |

Weapon condition degrades with use; repair at the carriage-house bench.

**Skill progression (simple).** Completed nights and story beats earn **Insight**, spent at the attic desk. Three short tracks of four skills each, 12 in total. No branching trees.

| Track | Skills (in order) |
|---|---|
| **Body** | +Stamina · faster stamina regen · longer dodge window · +Health |
| **Steel** | Wider parry window · faster heavy-attack recovery · bigger stagger · weapon-specific finisher |
| **Mind** | Slower Madness gain · longer Resolve window · steadier aim · better wound treatment |

New weapons and hearse upgrades are bought with Money, not Insight.

#### Enemies

| Enemy | Behavior |
|---|---|
| Cemetery watchman | Patrols, investigates noise, club, may flee to ring the alarm bell |
| Rival resurrectionist | Tools, flanks, flees if his partner falls |
| Constable | Prefers arrest, calls for help with a whistle, baton |
| Asylum orderly | Aggressive, restraint grabs |
| Masque enforcer | Disciplined, armed, hard to stagger |
| The Failures | The Society's living Valdemar subjects (see below): erratic, wrong-jointed movement, no pain response, disturbing attack patterns |

**The Failures, defined.** They are real people, not raised dead: Ashworth patients and other subjects the Society held between life and death with the Valdemar procedure. They are drugged, mesmerized and surgically altered, and some carry Matthias Kovary's surgical marks. They are physically real, can hurt Anselm, and are fought honestly.

**Unreliable aftermath:** when a Failure falls while Madness is Agitated or higher, the body may resolve into something more ordinary: an asylum patient in a nightgown, or an orderly. The fight was real; what Anselm saw may not have been. This raises Madness and can add Evidence. The game never confirms which version was true, and never confirms the supernatural.

- **Readable telegraphs** for windup, attack, recovery, and grab.
- **Morale:** enemies break, flee, surrender, or raise alarms. Not every fight ends in death.

#### Consequences

Every fight feeds other systems:
- Killing a constable: major Suspicion jump.
- Killing a rival: lost future business.
- Killing witnesses: deeper investigation and more Evidence.
- Executions: Madness up.
- Unconscious enemies survive as witnesses.
- Blood on clothes: Standing risk at day events.

#### Combat and Madness

Madness affects **perception and judgment, not just damage**. At high Madness the stamina bar may flicker or lie visually, and the Imp urges "one more swing." The underlying numbers never change secretly. Hallucinated attackers create doubt but never deal unavoidable damage.

**Vertical-slice test:** Can the player fight a watchman and a rival in the churchyard, survive a few mistakes, and still feel that escaping would have been smarter?

### 5.2 Madness and the Heartbeat (signature system)

Madness ranges from 0 to 100. A heartbeat audio track speeds up as it rises.

| Range | State | Effect |
|---|---|---|
| 0–24 | Composed | Normal perception, best stealth |
| 25–49 | Uneasy | Audio distortion, whispers |
| 50–74 | Agitated | Visual flicker, damage up, stealth down |
| 75–99 | Unstable | Hallucinated enemies and witnesses, false Suspicion alerts, the Imp speaks |
| 100 | Frenzy | Perverse Executions unlocked, huge damage, then crash |

- **Perverse Executions:** Poe-flavored finishers (floorboard burial, walling in, crushing). They drop rare reagents but leave lasting marks: permanent Madness floor increases and rumors that lower Standing.
- **Unreliable narrator rules:** At high Madness the game may show enemies that aren't there, rewrite a journal entry, or report a witness who doesn't exist. These are never cheap deaths. They're doubt.
- **Madness is useful.** Sometimes Frenzy is the best way to survive. That's the temptation.

### 5.3 Suspicion and Evidence (the Law)

"Heat" is a modern term. In 1898 New Providence, the law works through watchmen, constables, informants, newspapers, and Inspector Hale. Two linked but separate systems:

- **Suspicion:** what the authorities *believe*. Tracked per district.
- **Evidence:** what they can *prove*. Discrete items in Hale's case file (a witness description, a bloodied shovel, hearse tracks, a recovered specimen).

Anselm can be suspected without enough evidence to arrest him, and he can leave evidence that no one has found yet.

| Level | State | Meaning / Response |
|---|---|---|
| 0 | Unnoticed | No attention |
| 1 | Observed | Watchmen note unusual activity; extra patrols |
| 2 | Suspected | Constables question locals; graves watched |
| 3 | Under Inquiry | Hale connects incidents; newspaper reports; informants |
| 4 | Sought | Description circulated; gas-lantern checkpoints |
| 5 | Pursued | Active hunt: whistles, bloodhounds, roadblocks |

**Raises Suspicion:** open or disturbed graves, blood, discarded tools, witnesses, gunshots, the hearse at odd places, discovered specimens, harming constables.
**Lowers Suspicion:** concealing evidence, restoring graves, changing clothes, bribing watchmen or informants, alibis from day events, time passing quietly.
**Evidence** only goes away when it's destroyed, recovered, or discredited (a story mission can steal it back from the station house). Enough Evidence plus high Suspicion leads to arrest attempts (game over if caught). At the finale, high Evidence unlocks the Gallows choice.

Suspicion in the Old Quarter doesn't mean every constable in the city knows Anselm's face.

**As built.** From Suspected up, a constable walks St. Ambrose at night and a trestle always blocks one road up College Hill. Nobody searches a hearse below Under Inquiry, so the false floor is safe until then. An open grave left behind becomes Evidence at dawn, and so does a body. An arrest needs Pursued as well as three pieces of discovered Evidence.

**The hooded cloak.** Anselm can put on or take off the hood at any time. It's a trade-off, not an upgrade.

- **Hood on:** harder to see, and he tires less while sprinting, so he can run a little longer.
- **Hood off after a crime:** if he had the hood on when a crime was done, taking it off sheds some of the Suspicion from that crime. A description of a hooded figure doesn't fit a bareheaded student.
- **Hood on in conversation:** NPCs are wary of him, and he's harder to believe, so persuasion fails more often.

### 5.4 The Resurrection Economy

- **Obituaries** are the job board. The parlor gets death notices before the paper does.
- **Specimens** have attributes: freshness, condition, cause of death, age, and special traits. Value depends on the buyer.
- **Buyers:**

| Buyer | Wants | Unlocks |
|---|---|---|
| Dr. Wren (Ashcombe) | Fresh, any | Steady income, grades boost |
| Masque Society | Specific traits and moon phases | Huge pay, story, Madness |
| Moll's Docks Fence | Teeth, hair, bones, goods | Smuggling, black-market tools |
| Asylum Superintendent | "Subjects" | Ashworth access |

- **As built.** Moll's fence buys almost anything, however spoiled, at a low price, by road to the quay. Mr. Prosper calls at the parlor of an evening and takes only unmarked subjects, at a high price, for Madness. Anselm's deal with Moll decides the crew: pay her 15% of every Wren sale and they stay away, sell through her and they come as chance decides, defy her and they come every night with Big Dunn, and they hold the quay after dark.
- **Relationships** raise prices, unlock contracts, and open story missions. There's no mob hierarchy, only clients and rivals.
- **Other crimes:** occult smuggling at the docks, burglary of estates and institutions, asylum extractions.

### 5.5 Society and Standing (new, from the student premise)

- **Day activities:** lectures, exams (short anatomy mini-game: identify, dissect, diagnose), salons, balls, church, club visits.
- **Standing** gates access to Blackwater Hill, Masque events, Clara's arc, and the Return ending.
- **Wardrobe matters.** Dirt or blood on your clothes at a day event is a scandal.

**As built.** Digging leaves grave dirt and any landed blow leaves blood. On College Hill by daylight that costs Standing once a day (2 for dirt, 7 for blood) until he changes at the attic wardrobe. Clara receives him at Standing 8, then 14, then 20, and each call takes a phase. A proper suit from E. Vance adds 1 Standing to every call.

### 5.6 Vehicles

1898 automobiles are rare, which makes them both a huge advantage and conspicuous.

| Vehicle | Strength | Weakness | Unlock |
|---|---|---|---|
| **Kovar Electric Hearse** | Silent, never searched at first, coffin bay hides cargo | Short range, must recharge at the parlor | Start (repo man subplot) |
| **Gasoline runabout** | Fast | Loud, unreliable, raises Suspicion | Act I late |
| **Steam wagon** | Huge cargo, rams barricades | Slow warm-up, smoke trail | Act II |

- **Garage upgrades:** batteries/boiler, false floor, iron grille ram, smoke-valve dump, lamp shutters, reinforced wheels.
- **As built.** The runabout is sold at Marsh's Auction Rooms for $85 once Hale has called. It's faster than the hearse, raises Suspicion each outing, stalls now and then, and has no coffin bay. Second battery bank, deeper false floor, lamp shutters, reinforced wheels and iron grille ram are fitted at the carriage-house bench. The boiler and smoke-valve wait for the steam wagon.
- **Horse-drawn carriages** are the common traffic. Your motor car stands out.
- **Driving should feel good, not simulate.** Arcade handling with weight.
- **Wren deals only at his back door.** A body reaches him in the hearse, so every sale is a drive. Stops are the yard at home, the side gate of St. Ambrose after dark, and the college's back door.

### 5.7 Home Base — Kovar & Sons Funeral Parlor

| Room | Function |
|---|---|
| Front Parlor | Day business, customers, uncle scenes, cover story |
| Study | Obituaries, contracts, journal, Hale's newspaper clippings |
| Embalming Room → Lab | Process and preserve specimens, experiments |
| Cellar | Storage, hidden specimens, later secret passages |
| Carriage House | Garage, hearse charging, upgrades |
| Attic Room | Sleep, save, Madness recovery |

The parlor improves as money flows. Repairs, a rival's customers won back, and Tobias sobering up (or not) are all visible in the space.

---

## 6. World — New Providence (Hub)

Each district and each interior (parlor, college buildings, shops, crypts, mansions) loads as its own scene, linked by streets, doors, and vehicle routes. Players move freely between them, with no level-select screen.

| District | Content | Unlock |
|---|---|---|
| **Old Quarter** | Funeral parlor, St. Ambrose Churchyard, the *Chronicle* newspaper office, pubs | Start |
| **College Hill** | Ashcombe College, anatomy theater, Wren's office, the college green, Clara's family home | Start |
| **The Docks** | Moll's crew, warehouses, the Ferryman, smuggling, the steamship *Margarita* at her berth | Act I |
| **Merchant's Row** | Tailors, gunsmith, medical suppliers, auction house | Act I |
| **Blackwater Hill** | Mansions, Masque Society, the masquerade | Act II (Standing gate) |
| **Ashworth Grounds** | Asylum, potter's field, experimental wards | Act II |

The atmosphere is permanent fog, whale-oil-stained piers, gas lamps (with electric lamps only on College Hill and Blackwater Hill, which makes the class divide visible), cobblestone, and bells.

**Fog and smog.** The fog never lifts, but it isn't the same everywhere, and who breathes what is part of the class divide.

| Area | Air |
|---|---|
| Old Quarter, St. Ambrose | Heavy gray-blue fog, sea damp mixed with soot |
| The Docks | Sea fog on the piers, brown-gray coal smog on the warehouse side |
| Merchant's Row, Ashworth Grounds | Standard city fog |
| College Hill, Blackwater Hill | Thinner air above the worst of it |

Fog also plays. Each night's fog level changes how far watchmen can see, and how far Anselm can see them. Roads the hearse drives stay clear enough to steer at speed.

**College Hill as built.** Ashcombe College follows the owner's exterior art: red brick and sandstone Collegiate Gothic, a clock tower with turrets and a spire over a pointed-arch door, the double stair, and a forecourt with a round hedged garden behind railings. Behind it is the college green, modelled on Brown University's Main Green in Providence: lawns under elms, crossing paths and a sundial, a Georgian hall with a cupola facing the college across the grass (after University Hall), a white Doric temple front (after Manning Hall) and plain brick halls. Iron gates off the street, after the Van Wickle Gates, lead to it, and a garden door goes back into the college. Across the road the Ashcombe house has its walled garden and conservatory between neighbouring villas, and the street ends at a stone lookout over the city.

**Street life.** Traffic and passers-by follow the rules of the open-world games the owner holds up as the standard. Carriages, riders and the odd motorcar keep to the right, ride curves round corners, ease into speed and out of it, slow for bends, and keep a gap to whatever is ahead, stopping for a person in the road. Horses walk in four beats and trot in two, with a driver or rider seated on them. Passers-by stroll at their own pace, stop now and then, turn round at the end of their walk, and step aside for Anselm.

---

### Nods to Poe

*Undertaken* is an Arx Labz Production, written after the works of Edgar Allan Poe. Mission titles nod to him, and so does the world. Nods reward looking closely, and none is needed to finish the game.

- **In the game now:** stones in St. Ambrose for Lenore, Annabel Lee, Madeline Usher, Fortunato, Ligeia and E. A. P.; a cask of Amontillado by the pub; "Nevermore" and a tapping among the Imp's whispers; a heart beating under the parlor boards by the cellar door, heard only once Madness reaches Uneasy; a raven on a pale bust above the cellar door; a purloined letter in the card rack on the mantel; the tall clock's crescent pendulum; a one-eyed black cat in the carriage house; a gold-bug under glass in Wren's office; and the Dupin Prize at Ashcombe.
- **Planned:** a Rue Morgue street sign, once there's a street for it.

## 7. Main Story Missions

Twenty principal missions across three acts. Side contracts, character missions, academic activities and repeatable night jobs are separate from this count.

**Four strands intersect in every mission:** the family story (the Kovary secret), the criminal story (the resurrection business), the psychological story (the Imp), and the academic and social story (Grades and Standing).

### ACT I — The Resurrectionist (Michaelmas, autumn 1898)

| # | Mission | Location | Summary | Outcome |
|---|---|---|---|---|
| 01 | **A Poor Welcome** | Kovar & Sons | Anselm arrives. Tobias keeps up the act until the truth spills out: the parlor is failing, the estate is someone else's, the allowance is gone, and the inheritance is locked behind a degree. Tobias flinches when Anselm reaches for the cellar door. | The parlor becomes home base. Tuition is now urgent. |
| 02 | **The Anatomy Demonstration** | Ashcombe | First dissection. Wren notices Anselm's skill, mentions the cadaver shortage, and stares a moment too long at the Kovary name. | The link between the college and the trade. First tuition notice. |
| 03 | **Three Days' Grace** | Kovar & Sons, College Hill | Wren makes the offer explicit. Refusing doesn't pay the bill. Tobias pushes, too knowingly. | Anselm accepts, or runs out of alternatives. |
| 04 | **St. Ambrose** | St. Ambrose Churchyard | The first dig, with stealth, a watchman, and a rival crew. Anselm's first real fight. | He crosses the line. |
| 05 | **Fresh Material** | Kovar & Sons, Ashcombe | Wren pays and is impressed: "Your father had the same hands." The first tuition payment. That night, the Imp is heard for the first time. | The core loop is established. **Vertical slice ends here.** |
| 06 | **The Premature Burial** | St. Ambrose | The grave he opens holds someone still alive. Rescue, rebury, silence, or sell. **Imp moment:** it urges him to finish what the grave started. | Consequences for Madness, Suspicion, Evidence and buyers. |
| — | **Sack-'Em-Up Men** (side) | The Docks | An unsigned note brings Anselm to Moll Garrity's warehouse. She offers terms for the churchyard. | Pay her, sell through her, or defy her. Sets how her crew behave. Not one of the twenty principal missions. |
| 07 | **A Particular Heart** | Kovar & Sons | A Masque Society intermediary offers several times the usual price for a heart "untouched by sickness." The intermediary already knows the parlor's layout. | **Act I ends:** Anselm enters the Society's service. |

### ACT II — The Imp of the Perverse (Lent, winter 1899)

| # | Mission | Location | Summary | Outcome |
|---|---|---|---|---|
| 08 | **The Tell-Tale Heart** | A cemetery, Kovar & Sons | The first major Society contract: the heart must arrive undamaged. Back home, a heartbeat follows him through the house, louder near the cellar. **Imp moment:** go back and check the grave. | The Imp becomes intrusive. |
| 09 | **The Ferryman's Due** | The Docks | Moll Garrity and the Ferryman open a water route. Moll mentions that an old Kovary once ran these docks. | The operation expands. Moll becomes rival or ally. |
| 10 | **M. Valdemar** | Ashworth Grounds | The Society wants a mesmerized patient extracted before the procedure ends. Anselm sees what they are really after: holding death open. The procedure notes use his father's surgical shorthand. | **The Society's goal is revealed.** Ashworth unlocks. |
| 11 | **The Cask of Amontillado** | Blackwater Hill | At the masquerade, wall up a blackmailer, free him, expose the scheme, or find another way. The blackmailer claims to know "what the Kovarys are." | Anselm is implicated in Society politics. |
| 12 | **The Black Cat** | Kovar & Sons | A one-eyed cat haunts the carriage house. Tobias falls apart, and the trail leads to a bricked-up section of the cellar. Kept ambiguous. **Imp moment:** tear the wall down, or seal it deeper. | The house itself becomes a threat. |
| 13 | **The Masque of the Red Death** | Old Quarter, Blackwater Hill | Typhoid in the Old Quarter while the rich hide behind their gates. Anselm retrieves something from a sealed gathering. | The class divide, and the Society's indifference, made plain. |
| 14 | **The Father's Name** | Society property | A ledger shows Matthias Kovary as the Society's supplier and surgeon, paid for "material" for twenty years. The fortune was theirs. | **Act II ends:** his father wasn't their victim. He was one of them. |

### ACT III — The Fall of the House of Kovary (Trinity, spring 1899 → 1900)

| # | Mission | Location | Summary | Outcome |
|---|---|---|---|---|
| 15 | **William Wilson** | College Hill, Wren's home | Poe's doppelgänger story. Anselm uncovers Wren's past as Matthias's partner, the one who stayed. In Wren he sees his own future. The Imp is at its loudest, now speaking in Matthias's voice. Confront, spare, or replace Wren. | Wren's fate is decided. |
| 16 | **The Dead Letter** | Docks, Merritt & Crane salvage office | The rest of the *Aurelia* salvage, held against the Kovarys' unpaid bill, surfaces with Matthias's notebooks and **two sealed letters**: one surrendering the notebooks to the Society, one confessing everything to the press. Which he meant to send is never revealed. Tobias admits he knew all along. | Anselm holds both letters. |
| 17 | **Hale's Inquiry** | Old Quarter, College Hill | Hale's case reaches its peak. A confrontation built on evidence and character, not a boss fight. Mislead him, feed him the Society, destroy the case, or confront him. | Hale's role in the finale is set. |
| 18 | **The Final Examination** | Ashcombe | Final exams and the college's verdict. Clara and Wren (if still alive) shape the outcome. | Graduation, and the inheritance, are decided. |
| 19 | **The Fall of the House of Kovary** | Kovar & Sons | The Society comes to collect, Hale closes in, and the Imp drives Anselm into the cellar. The walled-up remains of Matthias's era come to light as the parlor collapses or burns. Anselm escapes with the letters, saves or abandons Tobias, and faces what the family buried. | The house falls. Tobias's fate is decided. |
| 20 | **The Last Account** | The harbor where the *Aurelia* was lost | A ship to Vesz waits at dawn. Hale, the Society, Moll and Clara may each be present, depending on earlier choices. Anselm chooses what to do with the letters and with himself. | **One of the five endings.** |

### Mission Design Rules

Every principal mission must do at least two of these:
1. Advance the main story.
2. Develop a major character.
3. Introduce or expand a gameplay system.
4. Change a relationship with a faction or person.
5. Reveal part of the Kovary secret.
6. Create a consequence that carries into a later mission.

- No pure fetch quests.
- The resurrection business stays central through all three acts.
- **The Imp has a real decision moment in at least one mission per act**, with a short reward and a lasting cost.
- Each mission has: an introduction, a primary objective, optional secondary objectives, a main encounter, a key character scene, a decision (when meaningful), immediate and lasting consequences, rewards, and a hook into the next mission.

### Canon and Continuity Rules

1. **No revenge mystery.** The *Aurelia* is an accident. No one is hunted for killing Matthias.
2. The story's question is "what was my father, and am I becoming him?", never "who killed him?"
3. The Imp's nature is never explained.
4. Which letter Matthias meant to send is never revealed.
5. Anselm isn't a trained fighter. He improves through necessity.
6. Tobias is a coward and a liar, not evil.
7. Wren is a mirror, not the final villain.
8. Hale works from evidence and doesn't know everything the player knows.
9. The Masque Society is the antagonist organization: tempters and patrons chasing mastery over death.
10. Moll is a business rival, not a gang boss.
11. The secret is revealed in stages: hints in Act I, the father's name in Act II, the full truth and the letters in Act III.
12. Dread, guilt and implication over gore.

**Closing line of the narrative:** *The family he crossed an ocean to restore is the thing that destroyed it.*

## 8. Vertical Slice (MVP) Scope

**The slice ends when Anselm pays his first tuition bill.** It plays as a complete introduction:

1. Anselm arrives at Kovar & Sons.
2. He discovers Tobias's real financial situation.
3. He attends his first day at Ashcombe College.
4. Dr. Wren offers money for fresh anatomical material.
5. Anselm prepares for his first expedition (shovel, lantern, hearse).
6. He retrieves the requested specimen from St. Ambrose (Mission 04, an ordinary first job).
7. He meets the Imp for the first time.
8. He returns to the parlor and delivers the specimen.
9. Wren pays him.
10. He pays his first tuition bill.

| Component | Qty |
|---|---|
| Playable character | 1 (Anselm) |
| Locations | Old Quarter street, Kovar Parlor, St. Ambrose Churchyard, one Ashcombe interior (lecture hall/Wren's office) |
| Enemy types | 2 (watchman, rival resurrectionist) |
| Melee weapons | 2 (shovel, amputation saw) |
| Firearms | 1 (pepperbox) |
| Vehicle | 1 (electric hearse) |
| Buyer | 1 (Dr. Wren) |
| Specimen types | 3 |
| Systems | Movement, camera, stamina combat with Resolve, Madness, Suspicion + Evidence (1 constable, basic pursuit), digging, economy, calendar, save/load |

**In MVP:** simple parry, the first 2 skills in each track, game over screens, and night shuffling for St. Ambrose.

**Out of scope for MVP:** Standing/social events, multiple vehicles, other districts, combos, crafting trees, multiplayer.

## 9. Tone and Content Notes

- Horror comes from dread, guilt, and implication more than gore. Gore is present but stylized by the retro look.
- Historically grounded: real 1890s resurrection trade, medical-school demand, class anxiety, immigrant identity. Alt-history inventions are allowed and labeled as such internally.
- Avoid: mob/mafia tropes, real people as characters, real-world denominations as villains.

## 10. Decisions Log

| Question | Decision |
|---|---|
| Title | **Undertaken: Into the Madness** |
| Combat feel | Bloodborne middle ground, kept simple, with a simple parry |
| Genre blend | Souls-lite: simple controls, harsh failure. Roguelite shuffled nights, RPG story and skills, open-feeling districts |
| Skill progression | 3 tracks × 4 skills, earned with Insight |
| Failing grades / expulsion / unpaid tuition / failed mission | Game over (reload save) |
| Endings | Five, all chosen in the Act III finale. Never triggered by game overs. |
| Narrative spine | Inherited sin: Matthias was a resurrectionist and the Society's surgeon. No revenge mystery. |
| The *Aurelia* letters | Two letters (surrender or confession); which one he meant to send is never revealed |
| Finale | M19 the parlor falls; M20 the final choice at the harbor |
| Monetization | Open |
| World structure | **Confirmed:** each district and each interior loads separately. Players travel freely between them by foot or hearse, with short fog transitions and no level-select screen. The streets are the same walked or driven; there is no separate driving map. Since v0.6.0 the zones follow the owner's map: Ashworth Grounds - Blackwater Hill - the Docks, and Blackwater Hill - the Old Quarter - Merchants Row - College Hill, each passed through to reach the next. Street ends are fog with the next zone blurred in it, and going on is asked. Blackwater Hill is a through road from Act I (its houses and the Masque wait on Standing); Ashworth's gate opens in Act II. |
| The Failures | Real living Valdemar subjects (no raised dead), plus an unreliable aftermath at high Madness |
| Newspaper | The *Chronicle* |
| Clara's family home | Ashcombe Mansion, on College Hill |
| Inspector Hale's look | Plain suit. The helmet and uniform belong to constables. |
| Kovar & Sons building | Three-storey brick corner, with the attic under the roof and the cellar below |
| Ship at the Docks | The *Margarita* |
| How the amputation saw is got | Edmund Pike's errand on the college green, not the shop |
| The college green | Modelled on Brown University's Main Green |
| Lectures | Real-time cutscenes in the anatomy theatre, the whole lecture. Wren puts a question to Anselm, who answers aloud: right if he studied and slept, wrong if not (Grades +3 / -2). The first morning he gives Wren his name. Exams are oral, in the same theatre. No answer buttons on screen. |
| Practice | Melee, Digging, Carrying and Agility grow with use: blows and kills, digging, carrying bodies, rolling clear. Ten levels each, shown in the ledger. Separate from the Insight skills. |
| Bodies | Fallen men can be searched (money, sometimes pepperbox loads) and dragged out of sight. A watchman or constable left in the open: police at Kovar & Sons at dawn, game over. Hidden: Suspicion rises, no charge. |
| Caught by the watch | A $15 fine for curfew and trespass and a night in the cells; the game goes on. Watchmen run for the bell on sight; the rival attacks on sight. |
| The City Morgue | On Hill Road. One unclaimed body a night, $10 cash to the night attendant, into the hearse. Poorer stock than a churchyard and a little talk. |
| The hearse's charge | Only on the dynamo's leads in the garage, plugged in by the player. |

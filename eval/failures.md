# Three worst failures

These come from an earlier recorded run of the same model over my larger library (Mahabharata plus other texts), not from the single-document test in this repo. Replace them if the new run shows worse ones.

## 1. A wrong answer with a real quote attached

**Question:** How was Dronacharya misled into laying down his weapons?
**Answer:** He was "moved by ignorance and folly" and a desire for wealth for his sons and wives.
**Correct:** He was told Aswatthaman had been slain; it was an elephant of that name.

**Why it matters:** the quote was real and the citation pointed at the right chapter, so the answer looked trustworthy.
**Fix next:** check that the quoted sentence supports the claim, not only that it exists.

## 2. Answered from memory and got it wrong

**Question:** Who cursed Karna that his chariot wheel would sink into the earth?
**Answer:** Shukra.
**Correct:** A Brahmana whose cow Karna had killed (Santi Parva, p. 1385).

**Why it matters:** search missed the passage, and the warning label does not stop a wrong name from being read as fact.
**Fix next:** add meaning-based search beside keyword search, and test what is lost by refusing instead of answering from memory.

## 3. Picked the wrong person from a related passage

**Question:** How did Arjuna obtain the Gandiva bow?
**Answer:** Sakra (Indra) gave it to him.
**Correct:** He got it from Agni when the Khandava forest burned; it was Varuna's bow (Udyoga Parva, p. 752).

**Why it matters:** the retrieved passage was about Arjuna receiving weapons, but a different episode.
**Fix next:** re-rank passages so the one answering the question comes first.

## Also found

The passage on Yudhishthira and the dog is labelled "Drona Parva" in the data, which looks wrong. The section labels need checking at the chunking step.

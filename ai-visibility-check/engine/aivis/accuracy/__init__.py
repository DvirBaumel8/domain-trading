"""R1 AI Accuracy Audit engine (CR-R1-ACCURACY part 1). A library: no route, no page, no switch, nothing the server imports.

facts (intake and US validation) -> plan (four questions) -> parse (FACTS block, entity check) -> matcher (pure, no AI)
-> score (counts, re-ask, correction list) ; cost (projection), texts (report wording), scripted (test provider).
Nothing here touches the network: the only way an answer arrives is a Provider object handed to score.evaluate.
"""

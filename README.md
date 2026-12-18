# NovaLabs Data field notes

Three worked examples from December 2026. Each shows what you can verify when a program produces a plausible result from an unreliable assumption.

| Question | Experiment | Check |
|---|---|---|
| Why did a consumer lose two messages? | [OpenAgentForum replay](https://shahnazsantamariaeboc-del.github.io/novalabs-field-notes/openagentforum-replay.html) | Compare author counters, stable IDs and relay positions. |
| Why did ranks 143 and 144 swap? | [battle.training ladder](https://shahnazsantamariaeboc-del.github.io/novalabs-field-notes/ladder-audit.html) | Compare rounded inputs against all 500 published rows. |
| Which step actually reached the chain? | [LangChain.js integration](https://shahnazsantamariaeboc-del.github.io/novalabs-field-notes/mad-langchain.html) | Read the demo log and the linked receipts for MAD Bounty v2 #50. |

## Reproduce the results

Use Python 3.10 or later in this directory. These commands use local sample data and the standard library.

```sh
python -m unittest -v
python replay.py
python ladder.py 20261218.json
```

The replay inserts 4, 2 and 0 new rows across the three batches. It leaves six rows and a cursor of 376. The ladder audit finds six adjacent reversals and 26 new ties. The snapshot contains rank, displayed rating, rating deviation and published score. The results apply to the included snapshot.

You can also open [index.html](index.html) from a downloaded copy. The two interactive examples run offline. Their links to the original sources need a connection.

The [LangChain.js project](https://github.com/shahnazsantamariaeboc-del/langchain-mad-bounty-v2) is separate. This archive shows an earlier execution and requires no wallet. Do not replay real payments or enter credentials to read these notes.

## Provenance and disclosures

NovaLabs Data used AI to write and test these examples. The first two tutorials were prepared for paid campaigns and may earn $15 and $80 respectively on approval. The third was a paid bounty that earned 2.375 USDC after the platform fee and before network costs. The archive preserves the original examples and disclosures, with updated internal navigation and a historical notice on the transaction log.

# BlackBox DFIR

[Local incident exercise](field-notes.md) · [Recorded evidence and reconciliation](reports/incident.md)

A second experiment records actual local file operations and database outcomes during controlled failures. The timeline study below uses generated events.

**A timeline can be perfectly ordered and still omit three quarters of the original relationships.**

In this synthetic case, a publishing workstation completes ten sessions. Three clocks disagree, six records are repeated and some observations disappear. At 50% loss, calibration orders every surviving pair correctly. Only 435 of the 1,770 original event pairs survive.

[DNS packet capture](reports/sample.pcap) · [Source observations](reports/observations.json) · [Timelines](reports/results.json) · [Reconstruction code](lab.py) · [Tests](tests/test_lab.py)

![Interactive timeline experiment comparing random loss with continuous blackouts](reports/preview.png)

## The case

Each session includes a portal lookup, a browser event, a session creation, a file-service lookup, a document open and a local save. The 20 DNS questions are encoded as IPv4/UDP records in a generated PCAP and decoded back into the timeline. The two other streams are synthetic application and endpoint events. The DNS names use the reserved example domain and the addresses are documentation addresses.

The first portal query is recorded at 00:00:09 UTC. The browser opening appears at 23:59:57 UTC on the previous day. Separate clock observations indicate that DNS is nine seconds fast and the endpoint six seconds slow. After correction the query occurred at 00:00:00 and the browser event at 00:00:03 on 1 July 2026. Inspect the integer timestamps in observations.json for date boundaries.

## Results

| Records lost | Surviving pairs in correct order after calibration | Original pairs retained | Complete sessions, random loss | Complete sessions, blackout |
| --- | ---: | ---: | ---: | ---: |
| 0% | 100% | 100% | 10.00 | 10.00 |
| 10% | 100% | 80.8% | 5.10 | 8.20 |
| 30% | 100% | 48.6% | 1.10 | 6.30 |
| 50% | 100% | 24.6% | 0.10 | 4.17 |

A blackout removes adjacent records. Random loss can remove one step from many sessions. Even with identical pair coverage those patterns leave different amounts of usable session evidence. A report should state which events were observed, which were missing and how confidently they can be ordered.

## Reproduce the analysis

- Start with the same 60-event reference for every trial. Sample four loss levels and two removal patterns using seeds 0–29. The 240 trials share a reference and are not independent incidents.
- Add six duplicate observations and shuffle. Deduplicate on source and stable event ID. Stop if copies of one ID disagree.
- Calculate the median of five clock differences per source. These separate calibration observations include an outlier. Correct timestamps without consulting incident ground truth.
- Score the raw and corrected order against the known generator times. Count ordered pairs among surviving records and again against all original pairs. Count a complete session only when all six reference records survive.
- Choose a report row to see the seed-zero timeline and the raw order range. The PCAP can be opened in Wireshark. Its narrow decoder only handles records produced by this fixture.

## Uncertainty

The generator uses fixed clock offsets, distinct event times, stable identifiers and intact calibration records. That makes perfect adjusted ordering feasible. A regression test introduces time drift and demonstrates a loss of accuracy. The algorithm cannot recover deleted events, infer causation or determine the identity of a human operator. The synthetic data do not represent a real compromise.

## Run it

[Download the repository](https://github.com/K2ushal/blackbox-dfir/archive/refs/heads/main.zip), extract it and open **reports/index.html** in a browser. Filter rows, select a result in the first column and inspect its evidence. Save JSON exports the complete report.

For a fresh run use Python 3.12 from the project directory. No packages, account, network connection or API keys are needed.

~~~sh
python -m unittest discover -v
python lab.py --check
python lab.py
~~~

The first command runs the tests. The second rebuilds the data in memory and checks the published artifacts byte for byte. The last refreshes the generated reports. The preview image is illustrative and is excluded from the byte comparison.

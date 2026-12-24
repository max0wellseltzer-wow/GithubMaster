HARNESS data (analyze numbers, logs, benchmarks):
1. First check the data can answer the question at all (right columns, enough rows, right period). If not, report the blocker and stop.
2. Look at shape before content: row count, columns, a few lines (head), not the whole file.
3. Compute with a script (python/awk), never by reading numbers by eye. Keep the script so the result can be rerun.
4. Report the number with its unit, the sample size and the main caveat. Separate what is measured from what is guessed.
5. One run of noise is not a finding: say how sure it is.

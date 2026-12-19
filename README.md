# Reef Photo Belt Transect Summary

Aggregate labeled synthetic transect quadrats by zone and report relative counts and sampled coverage.

![Terminal capture of the synthetic sample](docs/demo.webp)

## Run

Use Python 3.11 or later. From the project directory, run the sample and its checks.

```sh
python app.py sample.json
python check.py
```

Add the `--json` option for structured output.

## Input and interpretation

Declare each mapped zone's area in square metres. Give each nonoverlapping quadrat a unique ID, zone name, sampled area, and mapping of labels to nonnegative whole counts. Area must be positive and may use thousandths of a square metre. The sample is synthetic.

Labels are trimmed and species names match case-insensitively. Relative percentages use the total number of observations as the denominator. Area coverage uses sampled area divided by mapped area. Count density uses sampled area, including quadrats where nothing was counted. A zone with no quadrats has no density estimate.

## Report field `observed_species`

Count distinct species with positive observations across all survey zones. JSON input supports UTF-8 with or without a byte order mark.

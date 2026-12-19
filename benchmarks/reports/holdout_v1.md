# Benchmark: holdout_v1

## Por conjunto

| conjunto | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| holdout | 10 | 0 | 0.2738 | 0.1944 | 0.2274 | 0.1944 | 0.8056 | 0.7262 | 0.0929 | 0.6333 | 0.0 | 1.396 |
| **total** | 10 | 0 | 0.2738 | 0.1944 | 0.2274 | 0.1944 | 0.8056 | 0.7262 | 0.0929 | 0.6333 | 0.0 | 1.396 |

## Por tipo de documento

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mixed_page | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 1.905 |
| native_table_unknown_terms | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.041 |
| native_table_wide | 2 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 | 0.0 | 0.073 |
| native_table_with_images | 2 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 1.0 | 1.0 | 0.0 | None | 0.223 |
| scanned_low_quality | 2 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 1.0 | 0.5366 | 0.4634 | 0.0 | 4.736 |

## Por complexidade

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| high | 8 | 0 | 0.149 | 0.1008 | 0.1202 | 0.1008 | 0.8992 | 0.851 | 0.1089 | 0.7421 | 0.0 | 1.735 |
| medium | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.041 |

## Por documento

| documento | GT | previstas | casadas | preço certo | falsas | erros silenciosos | tempo (s) | erro |
|---|---|---|---|---|---|---|---|---|
| holdout_graphics_1 | 8 | 8 | 0 | 0 | 8 | 8 | 0.416 |  |
| holdout_graphics_2 | 8 | 8 | 0 | 0 | 8 | 8 | 0.031 |  |
| holdout_low_quality_scan_1 | 100 | 21 | 0 | 0 | 21 | 12 | 4.317 |  |
| holdout_low_quality_scan_2 | 108 | 20 | 0 | 0 | 20 | 10 | 5.156 |  |
| holdout_mixed_1 | 25 | 25 | 25 | 25 | 0 | 0 | 1.841 |  |
| holdout_mixed_2 | 27 | 27 | 27 | 27 | 0 | 0 | 1.97 |  |
| holdout_two_line_header_1 | 120 | 120 | 0 | 0 | 120 | 0 | 0.076 |  |
| holdout_two_line_header_2 | 120 | 120 | 0 | 0 | 120 | 0 | 0.069 |  |
| holdout_variation_rows_1 | 30 | 30 | 30 | 30 | 0 | 0 | 0.041 |  |
| holdout_variation_rows_2 | 30 | 30 | 30 | 30 | 0 | 0 | 0.041 |  |

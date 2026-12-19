# Benchmark: holdout2_cego

## Por conjunto

| conjunto | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| holdout2 | 8 | 0 | 0.8529 | 0.8529 | 0.8529 | 0.8529 | 0.1471 | 0.1471 | 0.1373 | 0.0098 | None | 0.957 |
| **total** | 8 | 0 | 0.8529 | 0.8529 | 0.8529 | 0.8529 | 0.1471 | 0.1471 | 0.1373 | 0.0098 | None | 0.957 |

## Por tipo de documento

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| native_list_english | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.367 |
| native_table_no_codes | 2 | 0 | 0.5625 | 0.5625 | 0.5625 | 0.5625 | 0.4375 | 0.4375 | 0.4375 | 0.0 | None | 0.048 |
| native_table_three_columns | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.059 |
| scanned_table_no_codes | 2 | 0 | 0.9688 | 0.9688 | 0.9688 | 0.9688 | 0.0312 | 0.0312 | 0.0 | 0.0312 | None | 3.353 |

## Por complexidade

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| high | 2 | 0 | 0.9688 | 0.9688 | 0.9688 | 0.9688 | 0.0312 | 0.0312 | 0.0 | 0.0312 | None | 3.353 |
| medium | 6 | 0 | 0.8 | 0.8 | 0.8 | 0.8 | 0.2 | 0.2 | 0.2 | 0.0 | None | 0.158 |

## Por documento

| documento | GT | previstas | casadas | preço certo | falsas | erros silenciosos | tempo (s) | erro |
|---|---|---|---|---|---|---|---|---|
| holdout2_en_catalog_3 | 30 | 30 | 30 | 30 | 0 | 0 | 0.675 |  |
| holdout2_en_catalog_4 | 30 | 30 | 30 | 30 | 0 | 0 | 0.059 |  |
| holdout2_scanned_wide_no_codes_3 | 48 | 48 | 48 | 48 | 0 | 0 | 3.347 |  |
| holdout2_scanned_wide_no_codes_4 | 48 | 48 | 45 | 45 | 3 | 0 | 3.359 |  |
| holdout2_three_columns_3 | 27 | 27 | 27 | 27 | 0 | 0 | 0.061 |  |
| holdout2_three_columns_4 | 27 | 27 | 27 | 27 | 0 | 0 | 0.057 |  |
| holdout2_wide_no_codes_3 | 48 | 48 | 30 | 30 | 18 | 18 | 0.044 |  |
| holdout2_wide_no_codes_4 | 48 | 48 | 24 | 24 | 24 | 24 | 0.052 |  |

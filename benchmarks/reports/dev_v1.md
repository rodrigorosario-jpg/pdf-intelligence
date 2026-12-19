# Benchmark: dev_v1

## Por conjunto

| conjunto | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev | 18 | 0 | 0.5934 | 0.548 | 0.5698 | 0.548 | 0.452 | 0.4066 | 0.4006 | 0.009 | 1.0 | 0.307 |
| real | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0286 | 1.0 | 2.092 |
| **total** | 19 | 0 | 0.6489 | 0.6056 | 0.6265 | 0.6056 | 0.3944 | 0.3511 | 0.3459 | 0.0117 | 1.0 | 0.401 |

## Por tipo de documento

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| native_list_two_columns | 2 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 1.0 | 1.0 | 0.0 | None | 0.285 |
| native_table | 6 | 0 | 0.6296 | 0.6296 | 0.6296 | 0.6296 | 0.3704 | 0.3704 | 0.3704 | 0.0 | None | 0.061 |
| native_table_multipage | 2 | 0 | 0.9038 | 0.9038 | 0.9038 | 0.9038 | 0.0962 | 0.0962 | 0.0962 | 0.0096 | 1.0 | 0.08 |
| native_table_rotated | 2 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 | None | 0.066 |
| native_table_side_by_side | 2 | 0 | 0.9412 | 0.9412 | 0.9412 | 0.9412 | 0.0588 | 0.0588 | 0.0588 | 0.0 | None | 0.069 |
| native_table_unknown_terms | 2 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 1.0 | 1.0 | 0.0 | None | 0.061 |
| real_sample | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0286 | 1.0 | 2.092 |
| scanned_table | 2 | 0 | 0.9492 | 0.9492 | 0.9492 | 0.9492 | 0.0508 | 0.0508 | 0.0508 | 0.0 | None | 2.017 |

## Por complexidade

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| high | 7 | 0 | 0.7463 | 0.5885 | 0.6581 | 0.5885 | 0.4115 | 0.2537 | 0.2341 | 0.0341 | 1.0 | 0.419 |
| low | 4 | 0 | 0.9189 | 0.9189 | 0.9189 | 0.9189 | 0.0811 | 0.0811 | 0.0811 | 0.0 | None | 0.065 |
| medium | 8 | 0 | 0.5386 | 0.5386 | 0.5386 | 0.5386 | 0.4614 | 0.4614 | 0.4614 | 0.0044 | 1.0 | 0.553 |

## Por documento

| documento | GT | previstas | casadas | preço certo | falsas | erros silenciosos | tempo (s) | erro |
|---|---|---|---|---|---|---|---|---|
| dev_cards_1 | 21 | 21 | 0 | 0 | 21 | 21 | 0.481 |  |
| dev_cards_2 | 24 | 24 | 0 | 0 | 24 | 24 | 0.09 |  |
| dev_extra_numeric_1 | 31 | 31 | 0 | 0 | 31 | 31 | 0.063 |  |
| dev_extra_numeric_2 | 20 | 20 | 0 | 0 | 20 | 20 | 0.046 |  |
| dev_grid_grades_1 | 100 | 100 | 80 | 80 | 20 | 20 | 0.078 |  |
| dev_grid_grades_2 | 108 | 108 | 108 | 108 | 0 | 0 | 0.082 |  |
| dev_ref_valor_1 | 35 | 35 | 31 | 31 | 4 | 4 | 0.062 |  |
| dev_ref_valor_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.051 |  |
| dev_rotated_1 | 35 | 4 | 0 | 0 | 4 | 0 | 0.07 |  |
| dev_rotated_2 | 24 | 0 | 0 | 0 | 0 | 0 | 0.062 |  |
| dev_ruled_rs_1 | 25 | 25 | 20 | 20 | 5 | 5 | 0.072 |  |
| dev_ruled_rs_2 | 27 | 27 | 27 | 27 | 0 | 0 | 0.073 |  |
| dev_scanned_1 | 35 | 35 | 32 | 32 | 3 | 3 | 2.2 |  |
| dev_scanned_2 | 24 | 24 | 24 | 24 | 0 | 0 | 1.834 |  |
| dev_side_by_side_1 | 31 | 31 | 28 | 28 | 3 | 3 | 0.097 |  |
| dev_side_by_side_2 | 20 | 20 | 20 | 20 | 0 | 0 | 0.041 |  |
| dev_us_format_1 | 66 | 66 | 0 | 0 | 66 | 66 | 0.062 |  |
| dev_us_format_2 | 69 | 69 | 0 | 0 | 69 | 69 | 0.061 |  |
| real_tabela_exemplo | 105 | 105 | 105 | 105 | 0 | 0 | 2.092 |  |

# Benchmark: dev_v4

## Por conjunto

| conjunto | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev | 18 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0028 | 1.0 | 0.307 |
| real | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0286 | 1.0 | 2.639 |
| **total** | 19 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0061 | 1.0 | 0.429 |

## Por tipo de documento

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| native_list_two_columns | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.276 |
| native_table | 6 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.071 |
| native_table_multipage | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0096 | 1.0 | 0.106 |
| native_table_rotated | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.07 |
| native_table_side_by_side | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.07 |
| native_table_unknown_terms | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.08 |
| real_sample | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0286 | 1.0 | 2.639 |
| scanned_table | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 1.946 |

## Por complexidade

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| high | 7 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0115 | 1.0 | 0.496 |
| low | 4 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.071 |
| medium | 8 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0044 | 1.0 | 0.551 |

## Por documento

| documento | GT | previstas | casadas | preço certo | falsas | erros silenciosos | tempo (s) | erro |
|---|---|---|---|---|---|---|---|---|
| dev_cards_1 | 21 | 21 | 21 | 21 | 0 | 0 | 0.479 |  |
| dev_cards_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.073 |  |
| dev_extra_numeric_1 | 31 | 31 | 31 | 31 | 0 | 0 | 0.083 |  |
| dev_extra_numeric_2 | 20 | 20 | 20 | 20 | 0 | 0 | 0.059 |  |
| dev_grid_grades_1 | 100 | 100 | 100 | 100 | 0 | 0 | 0.106 |  |
| dev_grid_grades_2 | 108 | 108 | 108 | 108 | 0 | 0 | 0.106 |  |
| dev_ref_valor_1 | 35 | 35 | 35 | 35 | 0 | 0 | 0.078 |  |
| dev_ref_valor_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.059 |  |
| dev_rotated_1 | 35 | 35 | 35 | 35 | 0 | 0 | 0.073 |  |
| dev_rotated_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.066 |  |
| dev_ruled_rs_1 | 25 | 25 | 25 | 25 | 0 | 0 | 0.072 |  |
| dev_ruled_rs_2 | 27 | 27 | 27 | 27 | 0 | 0 | 0.075 |  |
| dev_scanned_1 | 35 | 35 | 35 | 35 | 0 | 0 | 2.054 |  |
| dev_scanned_2 | 24 | 24 | 24 | 24 | 0 | 0 | 1.838 |  |
| dev_side_by_side_1 | 31 | 31 | 31 | 31 | 0 | 0 | 0.056 |  |
| dev_side_by_side_2 | 20 | 20 | 20 | 20 | 0 | 0 | 0.083 |  |
| dev_us_format_1 | 66 | 66 | 66 | 66 | 0 | 0 | 0.077 |  |
| dev_us_format_2 | 69 | 69 | 69 | 69 | 0 | 0 | 0.082 |  |
| real_tabela_exemplo | 105 | 105 | 105 | 105 | 0 | 0 | 2.639 |  |

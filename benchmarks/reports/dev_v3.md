# Benchmark: dev_v3

## Por conjunto

| conjunto | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev | 18 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0028 | 1.0 | 0.304 |
| real | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0286 | 1.0 | 2.173 |
| **total** | 19 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0061 | 1.0 | 0.402 |

## Por tipo de documento

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| native_list_two_columns | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.267 |
| native_table | 6 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.066 |
| native_table_multipage | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0096 | 1.0 | 0.099 |
| native_table_rotated | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.066 |
| native_table_side_by_side | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.073 |
| native_table_unknown_terms | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.076 |
| real_sample | 1 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0286 | 1.0 | 2.173 |
| scanned_table | 2 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 1.957 |

## Por complexidade

| grupo | documents | crashed | item_precision | item_recall | item_f1 | price_correct_over_gt | not_identified_rate | incorrect_rate | silent_error_rate | review_rate | trap_review_recall | seconds_per_document |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| high | 7 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0115 | 1.0 | 0.426 |
| low | 4 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | None | 0.068 |
| medium | 8 | 0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0044 | 1.0 | 0.549 |

## Por documento

| documento | GT | previstas | casadas | preço certo | falsas | erros silenciosos | tempo (s) | erro |
|---|---|---|---|---|---|---|---|---|
| dev_cards_1 | 21 | 21 | 21 | 21 | 0 | 0 | 0.461 |  |
| dev_cards_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.072 |  |
| dev_extra_numeric_1 | 31 | 31 | 31 | 31 | 0 | 0 | 0.07 |  |
| dev_extra_numeric_2 | 20 | 20 | 20 | 20 | 0 | 0 | 0.054 |  |
| dev_grid_grades_1 | 100 | 100 | 100 | 100 | 0 | 0 | 0.095 |  |
| dev_grid_grades_2 | 108 | 108 | 108 | 108 | 0 | 0 | 0.103 |  |
| dev_ref_valor_1 | 35 | 35 | 35 | 35 | 0 | 0 | 0.077 |  |
| dev_ref_valor_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.055 |  |
| dev_rotated_1 | 35 | 35 | 35 | 35 | 0 | 0 | 0.07 |  |
| dev_rotated_2 | 24 | 24 | 24 | 24 | 0 | 0 | 0.062 |  |
| dev_ruled_rs_1 | 25 | 25 | 25 | 25 | 0 | 0 | 0.068 |  |
| dev_ruled_rs_2 | 27 | 27 | 27 | 27 | 0 | 0 | 0.071 |  |
| dev_scanned_1 | 35 | 35 | 35 | 35 | 0 | 0 | 2.069 |  |
| dev_scanned_2 | 24 | 24 | 24 | 24 | 0 | 0 | 1.845 |  |
| dev_side_by_side_1 | 31 | 31 | 31 | 31 | 0 | 0 | 0.065 |  |
| dev_side_by_side_2 | 20 | 20 | 20 | 20 | 0 | 0 | 0.08 |  |
| dev_us_format_1 | 66 | 66 | 66 | 66 | 0 | 0 | 0.076 |  |
| dev_us_format_2 | 69 | 69 | 69 | 69 | 0 | 0 | 0.077 |  |
| real_tabela_exemplo | 105 | 105 | 105 | 105 | 0 | 0 | 2.173 |  |

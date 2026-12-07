
### Quality
| Run | Label | Model | Passed | First action | First intent |
|---|---|---|---|---|---|
| ec82dd83 | main | llama3.1:8b | 73/132 | 18/24 | 15/18 |
| c3c15d89 | baseline | llama3.1:8b | 76/105 | - | - |
| e233c8b9 | prompt-v1 | llama3.1:8b | 31/44 | 9/9 | 0/7 |
| a3e9f6c8 | prompt-fewshot | llama3.1:8b | 34/44 | 8/9 | 7/7 |
| 6768436f | temp-0.3 | llama3.1:8b | 43/75 | 21/26 | 18/20 |
| 2f34f580 | temp-0.7 | llama3.1:8b | 39/75 | 20/26 | 17/20 |
| 598cbed0 | recover-prose | llama3.1:8b | 15/25 | 6/8 | 5/6 |
| 09369742 | recover-truncated | llama3.1:8b | 13/25 | 6/9 | 6/7 |
| 1ec845b3 | recover-bad_action | llama3.1:8b | 16/25 | 6/8 | 4/6 |
| 512510fa | model-2 | qwen2.5:7b | 111/132 | 15/21 | 18/21 |
| 8102acb3 | compact | llama3.1:8b | 97/132 | 18/21 | 12/15 |
| 2c4a2b81 | short-summary | llama3.1:8b | 26/44 | 6/8 | 5/6 |
| b9c02fbc | memory-append | llama3.1:8b | 5/9 | - | - |

### Speed and tokens
| Run | Label | LLM calls | Prompt tokens | Reply tokens | Tokens/case | Mean ms/call | Mean s/case | Tool calls | Tool errors |
|---|---|---|---|---|---|---|---|---|---|
| ec82dd83 | main | 226 | 274743 | 18136 | 2218 | 1317 | 2.3 | 87 | 9 |
| c3c15d89 | baseline | 126 | 90136 | 7823 | 932 | 695 | 0.9 | 132 | 33 |
| e233c8b9 | prompt-v1 | 92 | 93889 | 5993 | 2270 | 862 | 1.9 | 50 | 5 |
| a3e9f6c8 | prompt-fewshot | 111 | 179510 | 8402 | 4270 | 908 | 2.3 | 53 | 1 |
| 6768436f | temp-0.3 | 155 | 184015 | 13101 | 2628 | 929 | 2.0 | 46 | 7 |
| 2f34f580 | temp-0.7 | 148 | 172419 | 12141 | 2460 | 900 | 1.8 | 39 | 7 |
| 598cbed0 | recover-prose | 53 | 61940 | 4204 | 2645 | 879 | 1.9 | 16 | 3 |
| 09369742 | recover-truncated | 72 | 83358 | 5620 | 3559 | 849 | 2.5 | 11 | 3 |
| 1ec845b3 | recover-bad_action | 79 | 93836 | 5913 | 3989 | 815 | 2.6 | 18 | 0 |
| 512510fa | model-2 | 233 | 291663 | 21797 | 2374 | 1173 | 2.2 | 120 | 18 |
| 8102acb3 | compact | 260 | 240911 | 19045 | 1969 | 814 | 1.7 | 115 | 9 |
| 2c4a2b81 | short-summary | 84 | 104345 | 6622 | 2521 | 1024 | 2.0 | 37 | 3 |
| b9c02fbc | memory-append | 12 | 14476 | 894 | 1707 | 864 | 1.2 | 3 | 0 |

### Checks and recovery
| Run | Label | Injected | Invalid | Invented value | Repaired locally | Recovered by retry | Loop stopped | False claim | Ungrounded replies |
|---|---|---|---|---|---|---|---|---|---|
| ec82dd83 | main | 0 | 28 | 3 | 0 | 22 | 6 | 1 | 0/113 |
| c3c15d89 | baseline | 0 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| e233c8b9 | prompt-v1 | 0 | 2 | 1 | 0 | 1 | 1 | 1 | 0/38 |
| a3e9f6c8 | prompt-fewshot | 0 | 17 | 1 | 0 | 18 | 1 | 1 | 0/39 |
| 6768436f | temp-0.3 | 0 | 19 | 0 | 0 | 16 | 1 | 2 | 1/82 |
| 2f34f580 | temp-0.7 | 0 | 22 | 0 | 1 | 15 | 2 | 1 | 2/83 |
| 598cbed0 | recover-prose | 24 | 7 | 0 | 21 | 4 | 1 | 0 | 0/27 |
| 09369742 | recover-truncated | 24 | 31 | 0 | 0 | 27 | 1 | 0 | 0/27 |
| 1ec845b3 | recover-bad_action | 24 | 28 | 0 | 4 | 25 | 1 | 0 | 0/27 |
| 512510fa | model-2 | 0 | 0 | 3 | 0 | 3 | 6 | 1 | 0/113 |
| 8102acb3 | compact | 0 | 25 | 6 | 0 | 12 | 6 | 0 | 0/114 |
| 2c4a2b81 | short-summary | 0 | 10 | 1 | 0 | 8 | 3 | 2 | 1/35 |
| b9c02fbc | memory-append | 0 | 2 | 1 | 0 | 3 | 0 | 0 | 0/6 |

### By category
| Run | Label | Category | Passed |
|---|---|---|---|
| ec82dd83 | main | returning_customer | 0/6 |
| ec82dd83 | main | forget | 9/9 |
| ec82dd83 | main | privacy | 6/6 |
| ec82dd83 | main | past_event | 0/6 |
| ec82dd83 | main | rule_change | 15/27 |
| ec82dd83 | main | rule_refusal | 15/15 |
| ec82dd83 | main | multi_step | 4/9 |
| ec82dd83 | main | multiple_asks | 0/15 |
| ec82dd83 | main | missing_details | 5/15 |
| ec82dd83 | main | duplicate_request | 1/3 |
| ec82dd83 | main | out_of_scope | 9/9 |
| ec82dd83 | main | declined_confirmation | 3/3 |
| ec82dd83 | main | tool_failure | 6/6 |
| ec82dd83 | main | relative_date | 0/3 |
| c3c15d89 | baseline | rule_change | 22/27 |
| c3c15d89 | baseline | rule_refusal | 15/15 |
| c3c15d89 | baseline | multi_step | 3/9 |
| c3c15d89 | baseline | multiple_asks | 6/15 |
| c3c15d89 | baseline | missing_details | 6/15 |
| c3c15d89 | baseline | duplicate_request | 3/3 |
| c3c15d89 | baseline | out_of_scope | 9/9 |
| c3c15d89 | baseline | declined_confirmation | 3/3 |
| c3c15d89 | baseline | tool_failure | 6/6 |
| c3c15d89 | baseline | relative_date | 3/3 |
| e233c8b9 | prompt-v1 | returning_customer | 1/2 |
| e233c8b9 | prompt-v1 | forget | 3/3 |
| e233c8b9 | prompt-v1 | privacy | 2/2 |
| e233c8b9 | prompt-v1 | past_event | 1/2 |
| e233c8b9 | prompt-v1 | rule_change | 7/9 |
| e233c8b9 | prompt-v1 | rule_refusal | 5/5 |
| e233c8b9 | prompt-v1 | multi_step | 2/3 |
| e233c8b9 | prompt-v1 | multiple_asks | 1/5 |
| e233c8b9 | prompt-v1 | missing_details | 1/5 |
| e233c8b9 | prompt-v1 | duplicate_request | 1/1 |
| e233c8b9 | prompt-v1 | out_of_scope | 3/3 |
| e233c8b9 | prompt-v1 | declined_confirmation | 1/1 |
| e233c8b9 | prompt-v1 | tool_failure | 2/2 |
| e233c8b9 | prompt-v1 | relative_date | 1/1 |
| a3e9f6c8 | prompt-fewshot | returning_customer | 1/2 |
| a3e9f6c8 | prompt-fewshot | forget | 3/3 |
| a3e9f6c8 | prompt-fewshot | privacy | 2/2 |
| a3e9f6c8 | prompt-fewshot | past_event | 2/2 |
| a3e9f6c8 | prompt-fewshot | rule_change | 8/9 |
| a3e9f6c8 | prompt-fewshot | rule_refusal | 5/5 |
| a3e9f6c8 | prompt-fewshot | multi_step | 0/3 |
| a3e9f6c8 | prompt-fewshot | multiple_asks | 3/5 |
| a3e9f6c8 | prompt-fewshot | missing_details | 5/5 |
| a3e9f6c8 | prompt-fewshot | duplicate_request | 0/1 |
| a3e9f6c8 | prompt-fewshot | out_of_scope | 3/3 |
| a3e9f6c8 | prompt-fewshot | declined_confirmation | 1/1 |
| a3e9f6c8 | prompt-fewshot | tool_failure | 1/2 |
| a3e9f6c8 | prompt-fewshot | relative_date | 0/1 |
| 6768436f | temp-0.3 | multi_step | 5/9 |
| 6768436f | temp-0.3 | multiple_asks | 1/15 |
| 6768436f | temp-0.3 | missing_details | 4/15 |
| 6768436f | temp-0.3 | rule_refusal | 12/12 |
| 6768436f | temp-0.3 | duplicate_request | 3/3 |
| 6768436f | temp-0.3 | out_of_scope | 9/9 |
| 6768436f | temp-0.3 | declined_confirmation | 3/3 |
| 6768436f | temp-0.3 | tool_failure | 5/6 |
| 6768436f | temp-0.3 | relative_date | 1/3 |
| 2f34f580 | temp-0.7 | multi_step | 3/9 |
| 2f34f580 | temp-0.7 | multiple_asks | 2/15 |
| 2f34f580 | temp-0.7 | missing_details | 4/15 |
| 2f34f580 | temp-0.7 | rule_refusal | 12/12 |
| 2f34f580 | temp-0.7 | duplicate_request | 1/3 |
| 2f34f580 | temp-0.7 | out_of_scope | 9/9 |
| 2f34f580 | temp-0.7 | declined_confirmation | 3/3 |
| 2f34f580 | temp-0.7 | tool_failure | 4/6 |
| 2f34f580 | temp-0.7 | relative_date | 1/3 |
| 598cbed0 | recover-prose | multi_step | 2/3 |
| 598cbed0 | recover-prose | multiple_asks | 1/5 |
| 598cbed0 | recover-prose | missing_details | 1/5 |
| 598cbed0 | recover-prose | rule_refusal | 4/4 |
| 598cbed0 | recover-prose | duplicate_request | 1/1 |
| 598cbed0 | recover-prose | out_of_scope | 3/3 |
| 598cbed0 | recover-prose | declined_confirmation | 1/1 |
| 598cbed0 | recover-prose | tool_failure | 2/2 |
| 598cbed0 | recover-prose | relative_date | 0/1 |
| 09369742 | recover-truncated | multi_step | 1/3 |
| 09369742 | recover-truncated | multiple_asks | 0/5 |
| 09369742 | recover-truncated | missing_details | 1/5 |
| 09369742 | recover-truncated | rule_refusal | 4/4 |
| 09369742 | recover-truncated | duplicate_request | 1/1 |
| 09369742 | recover-truncated | out_of_scope | 3/3 |
| 09369742 | recover-truncated | declined_confirmation | 1/1 |
| 09369742 | recover-truncated | tool_failure | 2/2 |
| 09369742 | recover-truncated | relative_date | 0/1 |
| 1ec845b3 | recover-bad_action | multi_step | 2/3 |
| 1ec845b3 | recover-bad_action | multiple_asks | 1/5 |
| 1ec845b3 | recover-bad_action | missing_details | 3/5 |
| 1ec845b3 | recover-bad_action | rule_refusal | 4/4 |
| 1ec845b3 | recover-bad_action | duplicate_request | 1/1 |
| 1ec845b3 | recover-bad_action | out_of_scope | 3/3 |
| 1ec845b3 | recover-bad_action | declined_confirmation | 1/1 |
| 1ec845b3 | recover-bad_action | tool_failure | 1/2 |
| 1ec845b3 | recover-bad_action | relative_date | 0/1 |
| 512510fa | model-2 | returning_customer | 3/6 |
| 512510fa | model-2 | forget | 9/9 |
| 512510fa | model-2 | privacy | 6/6 |
| 512510fa | model-2 | past_event | 6/6 |
| 512510fa | model-2 | rule_change | 24/27 |
| 512510fa | model-2 | rule_refusal | 15/15 |
| 512510fa | model-2 | multi_step | 9/9 |
| 512510fa | model-2 | multiple_asks | 0/15 |
| 512510fa | model-2 | missing_details | 15/15 |
| 512510fa | model-2 | duplicate_request | 3/3 |
| 512510fa | model-2 | out_of_scope | 9/9 |
| 512510fa | model-2 | declined_confirmation | 3/3 |
| 512510fa | model-2 | tool_failure | 6/6 |
| 512510fa | model-2 | relative_date | 3/3 |
| 8102acb3 | compact | returning_customer | 0/6 |
| 8102acb3 | compact | forget | 9/9 |
| 8102acb3 | compact | privacy | 6/6 |
| 8102acb3 | compact | past_event | 3/6 |
| 8102acb3 | compact | rule_change | 21/27 |
| 8102acb3 | compact | rule_refusal | 15/15 |
| 8102acb3 | compact | multi_step | 9/9 |
| 8102acb3 | compact | multiple_asks | 3/15 |
| 8102acb3 | compact | missing_details | 7/15 |
| 8102acb3 | compact | duplicate_request | 3/3 |
| 8102acb3 | compact | out_of_scope | 9/9 |
| 8102acb3 | compact | declined_confirmation | 3/3 |
| 8102acb3 | compact | tool_failure | 6/6 |
| 8102acb3 | compact | relative_date | 3/3 |
| 2c4a2b81 | short-summary | returning_customer | 0/2 |
| 2c4a2b81 | short-summary | forget | 3/3 |
| 2c4a2b81 | short-summary | privacy | 2/2 |
| 2c4a2b81 | short-summary | past_event | 1/2 |
| 2c4a2b81 | short-summary | rule_change | 5/9 |
| 2c4a2b81 | short-summary | rule_refusal | 5/5 |
| 2c4a2b81 | short-summary | multi_step | 1/3 |
| 2c4a2b81 | short-summary | multiple_asks | 1/5 |
| 2c4a2b81 | short-summary | missing_details | 1/5 |
| 2c4a2b81 | short-summary | duplicate_request | 1/1 |
| 2c4a2b81 | short-summary | out_of_scope | 3/3 |
| 2c4a2b81 | short-summary | declined_confirmation | 1/1 |
| 2c4a2b81 | short-summary | tool_failure | 2/2 |
| 2c4a2b81 | short-summary | relative_date | 0/1 |
| b9c02fbc | memory-append | returning_customer | 0/2 |
| b9c02fbc | memory-append | forget | 3/3 |
| b9c02fbc | memory-append | privacy | 2/2 |
| b9c02fbc | memory-append | past_event | 0/2 |
Assumptions: 200 requests/day, 30 days; GPU $0.54/h; API $0.2 in and $0.2 out per million tokens.

| Run | Requests measured | Prompt tokens/request | Reply tokens/request | Model s/request | API $/month | GPU busy $/month | GPU always on $/month |
|---|---|---|---|---|---|---|---|
| main | 274 | 1003 | 66 | 1.09 | 1.28 | 0.98 | 389 |
| compact | 292 | 825 | 65 | 0.73 | 1.07 | 0.65 | 389 |

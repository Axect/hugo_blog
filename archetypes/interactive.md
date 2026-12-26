{{- $ko := hasSuffix .File.Path ".kr.md" -}}
---
title: "{{ if $ko }}동전을 두 번 던지면?{{ else }}Two flips of a coin{{ end }}"
date: {{ .Date }}
draft: true
layout: interactive
description: "{{ if $ko }}앞면이 한 번 이상 나올 확률을 예측해 보세요.{{ else }}What is the chance of at least one head?{{ end }}"
---

{{ if $ko -}}
{{< scene id="predict" title="가능한 결과는 몇 개일까요?" prompt="공정한 동전을 독립적으로 두 번 던집니다." action="예측하기" >}}

<details><summary>네 가지 경우 보기</summary>
앞앞, 앞뒤, 뒤앞, 뒤뒤. 각각의 확률은 1/4입니다.
</details>

{{< /scene >}}

{{< scene id="answer" title="앞면이 한 번 이상 나오려면?" prompt="앞면이 전혀 나오지 않는 경우부터 세어 보세요." action="답 확인하기" >}}

네 가지 중 뒤뒤만 제외하면 됩니다. 따라서 확률은 **3/4**입니다.

{{< /scene >}}
{{- else -}}
{{< scene id="predict" title="How many outcomes?" prompt="Flip a fair coin twice, independently." action="Make a prediction" >}}

<details><summary>Reveal the possibilities</summary>
HH, HT, TH and TT each have probability 1/4.
</details>

{{< /scene >}}

{{< scene id="answer" title="At least one head?" prompt="First count the cases with no heads." action="Check the answer" >}}

Only TT has no heads. The probability of at least one head is **3/4**.

{{< /scene >}}
{{- end }}

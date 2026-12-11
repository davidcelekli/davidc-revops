---
type: Source
title: "Hyndman and Athanasopoulos: Forecasting, principles and practice (3rd edition), evaluating forecast accuracy"
description: "Textbook section on forecast errors, test sets, MAE, RMSE, MAPE and scaled errors (online edition, read December 2026)."
status: stable
tags: [source, forecasting]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
resource: https://otexts.com/fpp3/accuracy.html
x-revops-published: "3rd edition, online, last updated 2026-12-05"
x-revops-read: "2026-12-11"
x-revops-evidence: research
x-revops-licence: "Copyright OTexts; no open licence stated; summarised only"
---

# Hyndman and Athanasopoulos: Forecasting, principles and practice (3rd edition), evaluating forecast accuracy

## What it is

A textbook by Rob Hyndman and George Athanasopoulos of Monash University, free to read online. The section on evaluating point forecast accuracy, in chapter 5, was read.

## What it supports

- Judge a forecast on data it wasn't built from (a test set), not on how well it fits the past.
- A forecast error is the actual minus the forecast.
- Mean absolute error (MAE) and root mean squared error (RMSE) are in the data's own units.
- Mean absolute percentage error (MAPE) is unit-free, but breaks down when actual values are zero or near zero, and penalises negative errors more than positive ones.
- Scaled errors compare a method with a simple benchmark, such as "same as last period" (naive) or "same as the same period last year" (seasonal naive). Below 1 means the method beats the benchmark.

## Limits and bias

- General forecasting theory, not about sales forecasts.

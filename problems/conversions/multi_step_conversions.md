---
name: Cross-Domain Conversion Chains
description: Multi-step conversions that chain across different unit systems
type: qa
weight: 4.0
---

# Problem

Perform each multi-step conversion. Show only the final answer.

# Test Cases

## case_1
Convert 12.75 miles to meters. (1 mile = 1.609344 km)
-->
{{num:20519.136 | tol:0.01}} (meters|m)?

## case_2
Convert 451°F to Celsius. (C = (F - 32) × 5/9)
-->
{{num:232.778 | tol:0.01}} (°C|C|degrees Celsius)?

## case_3
Convert 17.5 gallons to liters. (1 gallon = 3.78541 liters)
-->
{{num:66.244675 | tol:0.01}} (liters|L)?

## case_4
A room is 37 feet by 29 feet. What is its area in square meters? (1 foot = 0.3048 m)
-->
{{num:99.68496192 | tol:0.01}} (square meters|m²|sq m)?

## case_5
Convert 83 mph to meters per second. (1 mile = 1609.344 meters)
-->
{{num:37.10432 | tol:0.01}} (m/s|meters per second)?

## case_6
A container holds 12 cubic feet. How many liters is that? (1 cubic foot = 28.3168 liters)
-->
{{num:339.8016 | tol:0.01}} (liters|L)?

## case_7
Convert 7.25 kilograms to ounces. (1 kg = 2.20462 lbs, 1 lb = 16 oz)
-->
{{num:255.73592 | tol:0.01}} (ounces|oz)?

## case_8
An object travels at 72 mph for 3.5 seconds. How many feet does it travel? (1 mile = 5280 feet)
-->
{{num:369.6 | tol:0.01}} (feet|ft)?

## case_9
Convert 310 K to Fahrenheit. (C = K - 273.15, F = C × 9/5 + 32)
-->
{{num:98.33 | tol:0.01}} (°F|F|degrees Fahrenheit)?

## case_10
A recipe calls for 875 mL of oil. How many US tablespoons is that? (1 tbsp = 14.7868 mL)
-->
{{num:59.1744 | tol:0.01}} (tablespoons|tbsp)?

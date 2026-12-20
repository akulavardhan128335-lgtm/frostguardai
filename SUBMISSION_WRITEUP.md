# FrostGuard AI — Winter Preparedness Assistant

## Problem
People need clear, accessible ways to understand local cold-weather conditions and prepare for everyday activities. Weather values alone may not explain what practical steps a person should consider.

## Solution
FrostGuard combines live weather data with an explainable preparedness heuristic, practical recommendations, a user checklist and a guided safety assistant. A user searches for a city, reviews current conditions and sees which weather factors contributed to the assessment.

## Target users
People planning outdoor activities or travel, households preparing for colder conditions, and people who want a simple preparedness checklist. The product is informational and is not intended to replace official warnings or professional advice.

## How it works
1. The user enters a city.
2. The backend resolves the city and retrieves current and daily forecast data from Open-Meteo.
3. A transparent heuristic evaluates temperature, apparent temperature, wind and precipitation.
4. FrostGuard displays the risk category, contributing factors and practical recommendations.
5. The guided assistant answers common preparation questions and escalates potentially urgent medical symptoms to professional help.

## AWS integration
Complete this section only after deployment. Name the AWS services actually used, explain their role, and include evidence such as the deployed URL and service configuration screenshots. Do not claim services that were not used.

## Limitations
The score is a prototype heuristic, not an official meteorological alert or validated health-risk prediction. The assistant is rule-based in this version. Weather conditions can change; users should follow local authorities.

## Data source
Open-Meteo weather and geocoding APIs: https://open-meteo.com/

## Development tools and AI assistance
List the actual tools used by the team. Disclose AI coding assistance according to the event's rules.

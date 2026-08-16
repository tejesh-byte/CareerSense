# CareerSense

AI-powered career intelligence platform that helps job seekers discover relevant opportunities, understand their job compatibility, and identify skills they need to improve.

## Overview

CareerSense analyzes a candidate's technical skills, target job role, and experience against available job opportunities.

Instead of simply displaying job listings, the system ranks opportunities using a multi-factor recommendation engine and provides an explanation of the match.

## Key Features

- Personalized job recommendations
- TF-IDF based skill similarity
- Job-role similarity analysis
- Experience compatibility analysis
- Multi-factor job ranking
- Match percentage for every recommended job
- Top 10 job recommendations
- Skill gap detection
- Matched skill identification
- Skills-to-improve suggestions
- Candidate profile management
- User authentication
- Responsive career intelligence dashboard

## How It Works

CareerSense follows this workflow:

```text
Candidate Profile
       |
       v
Skills + Target Role + Experience
       |
       v
Text Preprocessing
       |
       v
TF-IDF Vectorization
       |
       v
Cosine Similarity
       |
       +-------------------+
       |                   |
       v                   v
Skill Similarity      Role Similarity
       |                   |
       +---------+---------+
                 |
                 v
        Experience Matching
                 |
                 v
        Weighted Match Score
                 |
                 v
        Top Job Recommendations
                 |
                 v
        Skill Gap Detection
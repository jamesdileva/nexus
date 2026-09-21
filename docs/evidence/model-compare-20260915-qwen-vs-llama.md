# Model comparison (automated scores)

Date (UTC): 2026-09-15T01:28:13.385730+00:00
Models: llama3.1:8b, qwen2.5:7b-instruct; runs per model: 3; temperature 0.3; num_predict 2048.
Evidence events: 679; friction signals: 15; workflows: 8.

## Automated scoreboard (higher is better)

| Model | Valid JSON | Drafts (total) | Grounded drafts | Avg latency |
| --- | --- | --- | --- | --- |
| llama3.1:8b | 3/3 | 15 | 6 | 68965ms |
| qwen2.5:7b-instruct | 3/3 | 13 | 8 | 62171ms |

## Blinded A/B rounds (labels shuffled per round)

### Round 1

#### Output A (56857ms)

```
{
  "insights": [
    {
      "title": "Frequent Code and Browser Switches",
      "description": "High frequency of switching between 'Code.exe' and 'firefox.exe' indicates a need for streamlined development workflow.",
      "category": "automation",
      "evidence": ["repeated_actions", "workflows"]
    },
    {
      "title": "Excessive Context Switching",
      "description": "Multiple instances of excessive context switching, especially during early morning hours, suggest a need for better task batching.",
      "category": "automation",
      "evidence": ["excessive_switching"]
    },
    {
      "title": "RuneLite and Browser Alternation",
      "description": "Frequent switching between 'RuneLite.exe' and 'firefox.exe' could benefit from automation to reduce friction.",
      "category": "automation",
      "evidence": ["repeated_actions"]
    },
    {
      "title": "Development Workflow Repetition",
      "description": "High consistency and frequency of the 'code.exe -> firefox.exe' sequence indicate a repetitive and possibly inefficient workflow.",
      "category": "workflow_improvement",
      "evidence": ["workflows"]
    }
  ],
  "recommendations": []
}
```

#### Output B (67267ms)

```
{
  "insights": [
    {
      "title": "Excessive Context Switching",
      "description": "The user is switching between apps excessively, indicating a need for improved workflow organization.",
      "category": "workflow_improvement",
      "evidence": ["excessive_switching"]
    },
    {
      "title": "Repeated App Sequences",
      "description": "The user is repeating similar app sequences, suggesting opportunities for automation.",
      "category": "automation",
      "evidence": ["repeated_actions"]
    },
    {
      "title": "Development Focus",
      "description": "The user's interests and app usage suggest a strong focus on development tasks.",
      "category": "app_idea",
      "evidence": ["Development"]
    },
    {
      "title": "Browser Usage Patterns",
      "description": "The user's browser visit count and app usage suggest opportunities for browser extension development.",
      "category": "app_idea",
      "evidence": ["Browsing"]
    },
    {
      "title": "Code Editor Integration",
      "description": "The user's frequent use of Code.exe and firefox.exe suggests opportunities for code editor integration with browsers.",
      "category": "app_idea",
      "evidence": ["code.exe -> firefox.exe", "firefox.exe -> code.exe"]
    }
  ],
  "recommendations": []
}
```

### Round 2

#### Output A (71395ms)

```
{
    "insights": [
        {
            "title": "Frequent Context Switches",
            "description": "High frequency of app switching, especially during early morning hours, indicates a need for better task batching.",
            "category": "automation",
            "evidence": ["excessive_switching"]
        },
        {
            "title": "Repetitive App Sequences",
            "description": "Repeating app sequences like 'Code.exe' -> 'firefox.exe' and 'firefox.exe' -> 'Code.exe' multiple times suggest automation opportunities.",
            "category": "automation",
            "evidence": ["repeated_actions"]
        },
        {
            "title": "Development and Browsing Dominance",
            "description": "Most of the time is spent on development and browsing, indicating potential for integrated tools that streamline these activities.",
            "category": "app_idea",
            "evidence": ["interests", "top_applications", "workflows"]
        },
        {
            "title": "Code and Firefox Workflow",
            "description": "The frequent sequence 'code.exe -> firefox.exe' and its variations suggest a need for a tool that can automate this workflow.",
            "category": "automation",
            "evidence": ["code.exe -> firefox.exe", "code.exe -> firefox.exe -> code.exe", "firefox.exe -> code.exe -> firefox.exe"]
        },
        {
            "title": "System Application Usage",
            "description": "Frequent switching to 'explorer.exe' and 'WindowsTerminal.exe' indicates a need for better integration of system tools with development workflows.",
            "category": "automation",
            "evidence": ["explorer.exe -> WindowsTerminal.exe", "WindowsTerminal.exe -> explorer.exe"]
        }
    ],
    "recommendations": []
}
```

#### Output B (69169ms)

```
{
  "insights": [
    {
      "title": "Excessive Context Switching",
      "description": "The user is switching between apps excessively, indicating a need for improved workflow organization and automation.",
      "category": "workflow_improvement",
      "evidence": ["excessive_switching"]
    },
    {
      "title": "Repeated App Sequences",
      "description": "The user is repeating app sequences, suggesting opportunities for automation and streamlining of daily tasks.",
      "category": "automation",
      "evidence": ["repeated_actions"]
    },
    {
      "title": "Code-Related Workflow Optimization",
      "description": "The user's workflows involving Code.exe are frequent and consistent, indicating potential for workflow optimization and automation.",
      "category": "workflow_improvement",
      "evidence": ["code.exe -> firefox.exe", "firefox.exe -> code.exe"]
    },
    {
      "title": "Browser-Related Workflow Optimization",
      "description": "The user's workflows involving firefox.exe are frequent and consistent, indicating potential for workflow optimization and automation.",
      "category": "workflow_improvement",
      "evidence": ["firefox.exe -> code.exe", "code.exe -> firefox.exe"]
    },
    {
      "title": "Development-Related Automation Opportunities",
      "description": "The user's interests and app usage patterns indicate opportunities for automation and workflow optimization in the development context.",
      "category": "automation",
      "evidence": ["Development", "Code.exe"]
    }
  ],
  "recommendations": []
}
```

### Round 3

#### Output A (58262ms)

```
{
    "insights": [
        {
            "title": "Frequent Code to Firefox Switching",
            "description": "User frequently switches between Code and Firefox, indicating a need for a more streamlined workflow.",
            "category": "automation",
            "evidence": ["repeated_actions"]
        },
        {
            "title": "High Context Switching During Early Morning",
            "description": "User experiences high context switching during early morning hours, suggesting a need for more structured task management.",
            "category": "workflow_improvement",
            "evidence": ["excessive_switching"]
        },
        {
            "title": "RuneLite and Browser Usage",
            "description": "User frequently switches between RuneLite and browser applications, indicating potential for automation to reduce friction.",
            "category": "automation",
            "evidence": ["repeated_actions"]
        },
        {
            "title": "Development and Browsing Dominance",
            "description": "Development and browsing are the top interests, highlighting the need for tools that integrate these activities more efficiently.",
            "category": "app_idea",
            "evidence": ["interests"]
        }
    ],
    "recommendations": []
}
```

#### Output B (70461ms)

```
{
  "insights": [
    {
      "title": "Excessive Context Switching",
      "description": "The user is switching between apps excessively, indicating a need to optimize workflow and reduce distractions.",
      "category": "workflow_improvement",
      "evidence": ["excessive_switching"]
    },
    {
      "title": "Repeated App Sequences",
      "description": "The user is repeating the same app sequences multiple times, suggesting opportunities for automation and streamlining.",
      "category": "automation",
      "evidence": ["repeated_actions"]
    },
    {
      "title": "Code.exe Dominance",
      "description": "The user spends a significant amount of time in Code.exe, indicating a strong interest in development and potential opportunities for workflow optimization.",
      "category": "app_idea",
      "evidence": ["Code.exe"]
    },
    {
      "title": "Firefox.exe Usage",
      "description": "The user uses Firefox.exe frequently, suggesting a need for browser-related workflow improvements and potential opportunities for automation.",
      "category": "app_idea",
      "evidence": ["firefox.exe"]
    },
    {
      "title": "RuneLite.exe Usage",
      "description": "The user uses RuneLite.exe extensively, indicating a strong interest in gaming and potential opportunities for workflow optimization and automation.",
      "category": "app_idea",
      "evidence": ["RuneLite.exe"]
    }
  ],
  "recommendations": []
}
```

## Blinding key (reveal AFTER voting)

```
{
  "round 1 Output A": "qwen2.5:7b-instruct",
  "round 1 Output B": "llama3.1:8b",
  "round 2 Output A": "qwen2.5:7b-instruct",
  "round 2 Output B": "llama3.1:8b",
  "round 3 Output A": "qwen2.5:7b-instruct",
  "round 3 Output B": "llama3.1:8b"
}
```

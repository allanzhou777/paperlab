# Third-party sources

## Jane Street Socratic Tutor

- Source: [janestreet/agent_skills, `socratic-tutor/SKILL.md`](https://github.com/janestreet/agent_skills/blob/45a7e47ad18b692e0df94df5619bc38b482f3d51/socratic-tutor/SKILL.md)
- Revision: `45a7e47ad18b692e0df94df5619bc38b482f3d51`
- License: MIT, Copyright 2026 Jane Street Group, LLC

PaperLab adapts four interaction ideas from the skill: a short cross-skill diagnostic,
one question at a time, a narrower question after an incorrect objective answer, and a
strict 0–5 evidence map. It does not copy or run Jane Street code. The Python session
state machine, JSON persistence, objective checks, self-assessment boundary, HTML flow,
paper packs, and executable mechanism checks are PaperLab project code.

The Jane Street skill is written for an LLM. PaperLab deliberately implements a bounded,
deterministic subset that runs offline and does not semantically grade free-form prose.

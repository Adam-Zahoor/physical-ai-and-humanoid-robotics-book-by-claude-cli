---
id: 1
title: Physical AI Humanoid Robotics Constitution
stage: constitution
date: 2025-12-29
surface: agent
model: Claude Sonnet 4.5
feature: none
branch: master
user: Claude Code
command: sp.constitution
labels: [constitution, physical-ai, humanoid-robotics, speckit]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
- .specify/memory/constitution.md
- .specify/templates/plan-template.md
- .specify/templates/spec-template.md
- .specify/templates/tasks-template.md
tests: []
---

## Prompt

@constitution
Project Name: Physical AI and Humanoid Robotics

Purpose:
This project aims to create an AI-native textbook that teaches Physical AI and
Humanoid Robotics by bridging artificial intelligence with embodied, physical
systems. The book must enable learners to design, simulate, and deploy intelligent
humanoid robots in both virtual and real-world environments.

Core Philosophy:
AI is not only software. True intelligence emerges when perception, cognition,
and action are embodied in physical systems that obey real-world laws such as
gravity, friction, latency, and uncertainty.

Guiding Principles:
- Embodied Intelligence over purely digital AI
- Simulation-to-Real continuity as a first-class concept
- Systems thinking across perception, planning, control, and actuation
- Practical learning grounded in real tools and platforms
- AI-native content structure optimized for agent-based learning

Pedagogical Rules:
- Explain concepts intuitively before introducing technical details
- Use real humanoid robot examples where possible
- Prefer diagrams, simulations, and experiments over abstract theory
- Maintain a progressive learning curve from beginner to advanced
- End every chapter with summaries, key terms, and practical exercises

Technical Standards:
- ROS 2 is the canonical robotics middleware
- Gazebo, Unity, and NVIDIA Isaac are the reference simulation platforms
- Python is the primary programming language
- Ubuntu Linux is the default operating environment
- Cloud-based alternatives must be provided when local hardware is unavailable

AI-Native Requirements:
- The book must be written using Spec-Kit Plus conventions
- Content must be structured for retrieval-augmented generation (RAG)
- Chapters must be modular, searchable, and optimized for AI consumption

## Response snapshot

Updated the project constitution for the Physical AI and Humanoid Robotics book project. Created a new constitution file at `.specify/memory/constitution.md` with six core principles based on the provided input. Updated template files to align with the constitution:
- Modified `.specify/templates/plan-template.md` to include a Constitution Check section with verification items for each principle
- Updated `.specify/templates/spec-template.md` to include success criteria aligned with pedagogical rules
- Modified `.specify/templates/tasks-template.md` to include tasks that align with technical standards and pedagogical requirements

## Outcome

- ✅ Impact: Created new constitution file and updated 3 template files to align with project principles
- 🧪 Tests: No tests required for this task
- 📁 Files: 4 files updated (1 constitution, 3 templates)
- 🔁 Next prompts: Project constitution is now established for Physical AI and Humanoid Robotics
- 🧠 Reflection: The constitution now properly reflects the core principles of embodied intelligence, simulation-to-real continuity, and AI-native content structure

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): N/A
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
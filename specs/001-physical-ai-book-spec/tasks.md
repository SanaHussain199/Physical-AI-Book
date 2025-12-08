# Tasks: Physical AI Book

**Input**: Design documents from `specs/001-physical-ai-book-spec/`
**Prerequisites**: plan.md, spec.md, data-model.md

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Phase 1: Setup (Docusaurus Project Initialization)

**Purpose**: Create a new Docusaurus project and configure it for the book.

- [ ] T001 Initialize a new Docusaurus project named `physical-ai-book` using `npx create-docusaurus@latest physical-ai-book classic`.
- [ ] T002 Navigate into the `physical-ai-book` directory after creation.
- [ ] T003 [P] Modify `docusaurus.config.js` to set the `title` to "Physical AI: A Hands-On Guide" and the `projectName` to "physical-ai-book".
- [ ] T004 [P] Delete the default content in the `blog/` directory.
- [ ] T005 [P] Delete the default tutorial documents in the `docs/` directory.

---

## Phase 2: User Story 1 - Content Structure (Priority: P1) 🎯 MVP

**Goal**: Implement the core chapter and lesson file structure for the book, ensuring clear navigation.

**Independent Test**: After this phase, starting the development server (`npm run start`) should show "Foundations of Physical AI" in the sidebar with three lessons listed correctly.

### Implementation for User Story 1

- [ ] T006 [US1] Create the chapter directory `docs/foundations-of-physical-ai`.
- [ ] T007 [US1] Create the category file `docs/foundations-of-physical-ai/_category_.json` with the label "Foundations of Physical AI" and position 1.
- [ ] T008 [P] [US1] Create the lesson file `docs/foundations-of-physical-ai/introduction-to-embodied-ai.md` with the frontmatter `sidebar_label: 'Intro to Embodied AI'` and a placeholder H1 title.
- [ ] T009 [P] [US1] Create the lesson file `docs/foundations-of-physical-ai/sensors-and-perception.md` with the frontmatter `sidebar_label: 'Sensors & Perception'` and a placeholder H1 title.
- [ ] T010 [P] [US1] Create the lesson file `docs/foundations-of-physical-ai/actuators-and-interaction.md` with the frontmatter `sidebar_label: 'Actuators & Interaction'` and a placeholder H1 title.

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently. The basic book structure is visible.

---

## Phase 3: User Story 2 - Content Guidelines (Priority: P1)

**Goal**: Document the content guidelines to ensure consistency for all current and future contributors.

**Independent Test**: The `CONTRIBUTING.md` file should exist in the project root and contain the required lesson format and content guidelines from the specification.

### Implementation for User Story 2

- [ ] T011 [US2] Create a `CONTRIBUTING.md` file in the project root.
- [ ] T012 [US2] Populate `CONTRIBUTING.md` with the "Lesson Format" (Introduction, Key Concepts, etc.) and "Content Guidelines" (tone, code style) from the feature specification.

**Checkpoint**: The project now has clear contribution guidelines.

---

## Phase 4: User Story 3 - Publishing Readiness (Priority: P2)

**Goal**: Verify that the implemented structure can be successfully built into a static site by Docusaurus.

**Independent Test**: The `npm run build` command should complete without errors, and a `build/` directory should be created.

### Implementation for User Story 3

- [ ] T013 [US3] Run `npm run build` from the project root to ensure the Docusaurus site builds successfully.
- [ ] T014 [US3] Verify that the `build/` directory is created and contains the static HTML, CSS, and JS files.

**Checkpoint**: The project is confirmed to be buildable and ready for deployment.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Final review and documentation cleanup.

- [ ] T015 [P] Review all generated pages in the live preview for correct titles, sidebar labels, and placeholder content.
- [ ] T016 [P] Update `README.md` with instructions on how to start the development server and run the build.
- [ ] T017 Validate the project by running through the steps in `specs/001-physical-ai-book-spec/quickstart.md`.

---

## Dependencies & Execution Order

- **Phase 1 (Setup)** must be completed first.
- **Phase 2 (US1)** depends on Phase 1.
- **Phase 3 (US2)** and **Phase 4 (US3)** can begin after Phase 2 is complete. They are largely independent of each other.
- **Phase 5 (Polish)** should be done last.

### Parallel Opportunities

- Within Phase 1, tasks T003, T004, and T005 can be done in parallel.
- Within Phase 2 (US1), tasks T008, T009, and T010 (lesson file creation) can be done in parallel after T006 and T007 are complete.
- Once Phase 2 is complete, different developers could work on Phase 3 and Phase 4 simultaneously.
- All tasks in Phase 5 can be worked on in parallel.

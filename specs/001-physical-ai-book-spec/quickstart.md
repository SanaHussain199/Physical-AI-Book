# Quickstart: Physical AI Book on Docusaurus

**Generated**: 2025-12-08
**Source**: `specs/001-physical-ai-book-spec/plan.md`

This guide provides the essential steps to set up the Docusaurus project for the Physical AI book and start adding content.

## 1. Project Setup

### Prerequisites
- Node.js (v18 or higher)
- npm or yarn

### Installation
1.  **Initialize the Docusaurus Site**:
    Open your terminal and run the following command to create a new Docusaurus project. We'll use the name `physical-ai-book`.

    ```bash
    npx create-docusaurus@latest physical-ai-book classic
    ```

2.  **Navigate to the Project Directory**:
    ```bash
    cd physical-ai-book
    ```

3.  **Start the Development Server**:
    Run the following command to start the local development server. Your site will be available at `http://localhost:3000`.

    ```bash
    npm run start
    ```

## 2. Content Development

### File Structure
All book content resides in the `/docs` directory. The structure follows the plan:

```text
/docs
└── /foundations-of-physical-ai
    ├── _category_.json
    ├── introduction-to-embodied-ai.md
    ├── sensors-and-perception.md
    └── actuators-and-interaction.md
```

### Adding a New Lesson
1.  **Create the Markdown File**:
    Add a new `.md` file inside the appropriate chapter directory (e.g., `docs/foundations-of-physical-ai/new-lesson.md`).

2.  **Add Frontmatter**:
    At the top of your new file, include the YAML frontmatter to define its title and sidebar label.

    ```markdown
    ---
    sidebar_label: 'New Lesson'
    title: 'Title for the New Lesson'
    ---

    Your lesson content starts here...
    ```

3.  **Verify in Browser**:
    If the development server is running, Docusaurus will automatically detect the new file and add it to the sidebar. Check your browser to see the new lesson.

### Creating a New Chapter
1.  **Create a Directory**:
    Inside the `/docs` directory, create a new folder for your chapter (e.g., `/docs/new-chapter`).

2.  **Add a Category File**:
    Inside the new directory, create a `_category_.json` file to define the chapter's title and its position in the sidebar.

    ```json
    {
      "label": "Title of the New Chapter",
      "position": 2 
    }
    ```

3.  **Add Lessons**:
    Add your lesson Markdown files to the new chapter directory as described above.

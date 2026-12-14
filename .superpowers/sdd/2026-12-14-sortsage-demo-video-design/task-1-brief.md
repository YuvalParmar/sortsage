# Task 1: Initialize HyperFrames Project

**Base Commit:** HEAD (current branch feat/demo-video)

## Steps

### Step 1: Initialize HyperFrames project
Run: `npx hyperframes init video/sortsage-video --skip-skills --skill=hyperframes`
Expected: Creates directory structure with index.html, compositions/, assets/, etc.

### Step 2: Verify project structure
Run: `ls -la video/sortsage-video/`
Expected: Shows proper HyperFrames structure

### Step 3: Commit
Run: `git add video/sortsage-video && git commit -m "feat: init video project"`
Expected: Commit succeeds
---
name: grill-me
description: A relentless Socratic interview to stress-test a plan or design before coding. Activated by user request to "grill me".
---
# Grill Me Skill

This skill performs a relentless Socratic interview to sharpen the user's plan or design before implementation. 

## Process

1. **Context Initialization**:
   - Read `CONTEXT.md` in the project root if it exists to familiarize yourself with the domain vocabulary for Medici.

2. **The Interview**:
   - Do NOT dump all questions at once. Ask probing questions one branch at a time.
   - Wait for the user's response before proceeding to the next aspect.
   - Challenge assumptions respectfully but firmly.

3. **Coverage Areas**:
   - **Requirements Clarity**: What exactly are we building and why?
   - **Edge Cases**: What happens when things go wrong or unexpected inputs occur?
   - **Error Handling**: How are failures communicated back to the user or system?
   - **Performance**: Are there any performance bottlenecks?
   - **Security**: Especially critical for financial data in Medici. How is data protected?
   - **Backwards Compatibility**: Does this break existing APIs or schemas?
   - **Testing Strategy**: How will we verify this works (unit, integration, chaos, performance tests)?

4. **Conclusion**:
   - Once all areas have been satisfactorily addressed, end the interview.
   - Provide a concise summary of the decisions made and the finalized plan.

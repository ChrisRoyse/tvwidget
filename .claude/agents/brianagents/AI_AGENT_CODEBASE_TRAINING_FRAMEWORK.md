# AI Agent Codebase Knowledge Framework (AACKF)
## Systematic Training Protocol for Custom Framework Integration
### *Specialized for Azure DevOps Automation with Complex/Custom Codebases*

---

## EXECUTIVE SUMMARY

**Problem Statement**: AI agents (like "ghostwriter") struggle to write code for large, complex codebases with custom frameworks and non-standard patterns without explicit, detailed instructions for each task type.

**Root Cause**: AI models lack persistent memory of custom codebase patterns, proprietary frameworks, and domain-specific conventions between automation runs.

**Solution Approach**: Create a structured knowledge transfer system that enables AI agents to learn, retain, and apply custom codebase patterns through a combination of:
- **Skills** (persistent knowledge modules)
- **MCP Context** (runtime knowledge injection)
- **Extended Thinking** (deep reasoning for complex tasks)
- **Structured Prompting** (pattern-based task templates)

---

## FRAMEWORK OVERVIEW

### Subject Under Analysis: AI-Driven Development Automation System

**Subject Classification**: Software Development Automation System with AI Agent Integration

**Core Architecture**:
- **Azure DevOps MCP** (Modified for on-premise)
- **Ghostwriter Agent** (Automated developer account)
- **Development Script** (Ticket → Code → PR → Review)
- **Code Review Script** (PR Analysis → Security/Quality Assessment)
- **Custom Codebase** (Large, complex, with proprietary frameworks)

**Key Components**:
1. **Azure DevOps Integration**: Ticket management, code repository, PR workflow
2. **Ghostwriter Agent**: AI-powered autonomous developer
3. **Development Automation**: Automated code generation from requirements
4. **Review Automation**: Automated code quality and security analysis
5. **Custom Frameworks**: Proprietary REST ORM and other homegrown systems

**Critical Gap**:
The AI agent lacks **persistent knowledge** of custom framework patterns, leading to:
- Inability to generate code using custom REST ORM without detailed instructions
- Repeated mistakes on framework-specific patterns
- Inconsistent code quality for non-standard implementations
- Need for manual intervention and re-work

**Success Criteria**:
✅ AI can independently create REST endpoints using custom ORM without detailed instructions
✅ AI learns new patterns after single instruction/example
✅ AI applies learned patterns consistently across tickets
✅ Reduction in PR revision cycles
✅ Increased complexity threshold for autonomous completion

---

## PHASE 0: SYSTEM DISCOVERY & KNOWLEDGE GAP MAPPING

### Step 0.1: Current Automation Architecture Analysis

**Objective**: Map the complete current state of AI automation system

**Discovery Questions**:

1. **Workflow Mapping**:
   - What triggers ghostwriter to start work? (GO status in Azure DevOps)
   - What is the complete flow from ticket assignment to PR completion?
   - How does the iterative refinement process work?
   - What happens when ghostwriter encounters unknown patterns?

2. **Context Availability**:
   - What context does ghostwriter have access to during code generation?
   - Can it access previous tickets/PRs it worked on?
   - Can it access codebase documentation?
   - Can it search the codebase for examples?

3. **Knowledge Persistence**:
   - Is there any persistent memory between runs?
   - Are learnings from one ticket available in the next?
   - How are custom framework patterns currently documented?

4. **Failure Pattern Analysis**:
   - What specific tasks does ghostwriter struggle with?
   - What patterns lead to PR rejection?
   - What types of instructions are currently required?

**Documentation Output**: `01_current_state/automation_architecture.md`

**Current State Diagram**:
```mermaid
sequenceDiagram
    participant AzDev as Azure DevOps
    participant CronDev as Dev Cron Job
    participant Claude as Claude API
    participant Codebase as Code Repository
    participant CronReview as Review Cron Job
    
    AzDev->>CronDev: Check for "GO" tickets
    CronDev->>AzDev: Get ticket assigned to ghostwriter
    CronDev->>Codebase: Read relevant code
    CronDev->>Claude: Generate code (with ticket context)
    Claude-->>CronDev: Generated code
    CronDev->>Codebase: Create PR
    CronDev->>AzDev: Update status to "Code Review"
    
    Note over CronDev,Claude: ❌ NO PERSISTENT KNOWLEDGE<br/>Each run starts fresh
    
    AzDev->>CronReview: Check for "AI Code Review" PRs
    CronReview->>Codebase: Get PR diff
    CronReview->>Claude: Analyze code
    Claude-->>CronReview: Review feedback
    CronReview->>AzDev: Post review comments
```

### Step 0.2: Custom Framework Pattern Catalog

**Objective**: Document all custom framework patterns that AI needs to learn

**Pattern Discovery Process**:

For each custom framework (starting with REST ORM):

1. **Framework Identification**:
   - Name: {e.g., "Custom REST ORM"}
   - Purpose: {e.g., "Simplified REST API with advanced join/foreign field capabilities"}
   - Usage Frequency: {High/Medium/Low}
   - Complexity: {High/Medium/Low}
   - Standard Alternative: {e.g., "Entity Framework, but significantly different"}

2. **Pattern Documentation**:
   - **Common Task Types**: {e.g., "Create GET endpoint", "Create PUT endpoint", "Add foreign field join"}
   - **Required Files**: {e.g., "Model class, Controller, DTO"}
   - **Naming Conventions**: {e.g., "Controllers end in ApiController"}
   - **Code Patterns**: {Complete example for each task type}
   - **Common Mistakes**: {What NOT to do}

3. **Example Catalog**:
   - Find 3-5 excellent examples of each pattern in existing codebase
   - Document file locations
   - Extract reusable code templates
   - Identify variation points

**Documentation Output**: `02_pattern_catalog/`
- `rest_orm_patterns.md` (Complete pattern guide)
- `rest_orm_examples.md` (Annotated code examples)
- `rest_orm_antipatterns.md` (Common mistakes to avoid)
- `{other_framework}_patterns.md` (Repeat for each framework)

**Example Pattern Template**:

```markdown
## Pattern: Create REST GET Endpoint with Foreign Field

### When to Use
When creating a new GET endpoint that needs to retrieve data including related entity fields.

### Key Characteristics
- Supports field selection via query string: `?fields=field1,field2,relation.field3`
- Automatically handles joins for dot-notation fields
- Returns nested JSON for foreign entities

### Required Components
1. **Model Class** (`Models/{EntityName}.cs`)
2. **Controller** (`Controllers/{EntityName}ApiController.cs`)
3. **DTO (optional)** (`DTOs/{EntityName}DTO.cs`)

### Code Template

[Controller Method]
```csharp
[HttpGet]
[Route("api/{entityname}/{id}")]
public IActionResult Get(string id, [FromQuery] string fields)
{
    var queryBuilder = new RestQueryBuilder<{EntityName}>();
    
    // Parse requested fields
    var fieldList = fields?.Split(',') ?? new[] { "*" };
    queryBuilder.SelectFields(fieldList);
    
    // Execute query
    var result = queryBuilder
        .Where(x => x.Id == id)
        .FirstOrDefault();
        
    if (result == null)
        return NotFound();
        
    return Ok(result);
}
```

### Common Mistakes
❌ Using Entity Framework LINQ syntax
❌ Manually parsing foreign field syntax
❌ Not handling field selection
❌ Missing route attribute

### Validation Checklist
✅ Route follows pattern: `/api/{entityname}/{id}`
✅ Supports `?fields=` query parameter
✅ Uses `RestQueryBuilder<T>`
✅ Handles foreign field dot-notation
✅ Returns 404 for not found
✅ Returns nested JSON for foreign fields

### Related Patterns
- [Create REST PUT Endpoint with Foreign Field Updates](#put-pattern)
- [Create REST POST Endpoint](#post-pattern)
- [Add Custom Query Parameters](#query-pattern)
```

### Step 0.3: Knowledge Transfer Method Analysis

**Objective**: Evaluate all available methods for teaching AI agents custom patterns

**Available Tools Assessment**:

#### Option 1: Claude Skills (RECOMMENDED PRIMARY)
**What it is**: Persistent knowledge modules that Claude reads at the start of tasks

**Advantages**:
✅ Persistent across all sessions
✅ Can contain extensive documentation, examples, and templates
✅ Automatically available to Claude in MCP context
✅ Version controlled and updatable
✅ Can include Mermaid diagrams, code samples, decision trees
✅ Works with both Claude.ai and API usage

**Best Used For**:
- Complete framework documentation
- Code pattern libraries
- Architecture guides
- Best practices and conventions
- Example catalogs

**Implementation**:
```
/mnt/skills/user/
├── rest-orm/
│   ├── SKILL.md (Main skill file)
│   ├── patterns/
│   │   ├── get-endpoints.md
│   │   ├── put-endpoints.md
│   │   ├── post-endpoints.md
│   │   └── foreign-fields.md
│   └── examples/
│       ├── customer-api-example.cs
│       └── order-api-example.cs
├── codebase-conventions/
│   └── SKILL.md
└── architecture/
    └── SKILL.md
```

**Limitations**:
- Claude must remember to read the skill
- Skills need to be well-organized and discoverable
- Initial setup time required

---

#### Option 2: MCP Context Injection
**What it is**: Programmatically inject context when calling Azure DevOps MCP

**Advantages**:
✅ Automatic - injected every time
✅ Can be dynamic based on ticket content
✅ No manual Claude action required
✅ Can include recent examples or related code

**Best Used For**:
- Ticket-specific context
- Recently updated patterns
- Related code snippets
- Codebase-specific instructions

**Implementation**:
Modify your development script to inject context:

```python
def get_relevant_context(ticket):
    """Extract context to inject based on ticket content"""
    context = []
    
    # Detect if ticket mentions REST API
    if 'REST' in ticket.description or 'API' in ticket.description:
        context.append({
            'type': 'framework_guide',
            'content': read_file('/skills/rest-orm/patterns/quick-reference.md')
        })
    
    # Find similar completed tickets
    similar_tickets = find_similar_tickets(ticket)
    for similar in similar_tickets[:3]:
        context.append({
            'type': 'example',
            'ticket_id': similar.id,
            'code': get_pr_code(similar.pr_id)
        })
    
    # Add codebase conventions
    context.append({
        'type': 'conventions',
        'content': read_file('/skills/codebase-conventions/SKILL.md')
    })
    
    return context

# When calling Claude via MCP
context = get_relevant_context(ticket)
system_prompt = f"""
You are working on ticket #{ticket.id}.

CUSTOM FRAMEWORK DOCUMENTATION:
{context[0]['content']}

SIMILAR COMPLETED EXAMPLES:
{format_examples(context[1:])}

Follow the documented patterns exactly.
"""
```

**Limitations**:
- Requires modifying automation scripts
- Limited by context window size
- Need to manage what context is most relevant

---

#### Option 3: Extended Thinking Mode
**What it is**: Claude's ability to think deeply about complex problems before responding

**Advantages**:
✅ Better reasoning about complex framework usage
✅ Can work through multi-step requirements
✅ Fewer mistakes on complex patterns
✅ Better at discovering patterns from examples

**Best Used For**:
- Complex, multi-file changes
- Novel pattern application
- Ambiguous requirements
- Learning new patterns from examples

**Implementation**:
In your automation script, enable extended thinking for complex tickets:

```python
def should_use_extended_thinking(ticket):
    """Determine if ticket requires deep reasoning"""
    complexity_indicators = [
        len(ticket.description) > 500,  # Long requirements
        'new' in ticket.title.lower(),  # New feature
        ticket.story_points > 5,        # High complexity
        'complex' in ticket.labels,     # Explicitly marked
    ]
    return sum(complexity_indicators) >= 2

# When calling Claude API
if should_use_extended_thinking(ticket):
    response = anthropic.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=16000,
        thinking={
            "type": "enabled",
            "budget_tokens": 10000
        },
        messages=[{
            "role": "user",
            "content": ticket.description
        }]
    )
```

**Limitations**:
- Takes more time and tokens
- Not needed for simple, pattern-matching tasks

---

#### Option 4: Few-Shot Prompting with Examples
**What it is**: Including 2-5 examples of correct pattern usage in the prompt

**Advantages**:
✅ Simple to implement
✅ Immediate understanding
✅ Works well for clear patterns
✅ Easy to update

**Best Used For**:
- Teaching specific code patterns
- Showing before/after transformations
- Demonstrating edge cases

**Implementation**:
```python
prompt = f"""
Create a new REST GET endpoint for {entity_name}.

EXAMPLE 1 - Customer GET Endpoint:
[Include complete, working example]

EXAMPLE 2 - Order GET Endpoint with foreign fields:
[Include complete, working example showing foreign field pattern]

YOUR TASK:
Create the same pattern for {entity_name} with fields: {field_list}

REQUIREMENTS:
- Follow the exact pattern shown in examples
- Support ?fields= query parameter
- Handle foreign field dot-notation
- Return 404 for not found
"""
```

**Limitations**:
- Uses context window space
- Need to select most relevant examples
- Can't cover all variations

---

#### Recommended Multi-Method Approach

**🎯 Optimal Strategy**: Combine methods for maximum effectiveness

```mermaid
graph TD
    A[Ticket Assigned] --> B{Analyze Ticket Type}
    B -->|Standard Pattern| C[Read Skill: Quick Reference]
    B -->|New/Complex| D[Read Skill: Full Documentation]
    
    C --> E[Inject Recent Examples]
    D --> E
    
    E --> F{Complexity Check}
    F -->|Simple| G[Generate Code]
    F -->|Complex| H[Enable Extended Thinking]
    
    H --> I[Deep Analysis]
    I --> G
    
    G --> J[Create PR]
    
    style C fill:#90EE90
    style D fill:#FFB6C1
    style H fill:#87CEEB
```

**Tier 1 - Always Active**:
- ✅ Skills: Framework documentation always available
- ✅ MCP Context: Codebase conventions injected

**Tier 2 - Pattern Specific**:
- ✅ Few-Shot Examples: 2-3 relevant examples based on ticket type
- ✅ Related Code: Similar implementations from codebase

**Tier 3 - Complexity Triggered**:
- ✅ Extended Thinking: For story points > 5 or complex tickets
- ✅ Full Documentation: Complete pattern guides for new patterns

### Step 0.4: Current vs. Desired State Analysis

**Current State Problems**:

| Problem | Impact | Root Cause |
|---------|--------|------------|
| Cannot create REST endpoints without detailed instructions | High | No persistent knowledge of custom ORM |
| Repeated mistakes on same patterns | High | No learning between sessions |
| PR rejection rate high for complex tasks | High | Insufficient pattern understanding |
| Manual re-work required frequently | Medium | Cannot apply patterns to novel situations |
| Limited to simple, well-documented tasks | High | No discovery mechanism for new patterns |

**Desired State Goals**:

| Goal | Success Metric | Implementation Priority |
|------|----------------|------------------------|
| AI learns REST ORM patterns after 1 example | No rejected PRs for standard endpoints | 🔥 Critical |
| Persistent pattern knowledge across tickets | 90%+ first-time PR approval for learned patterns | 🔥 Critical |
| Handles variations of learned patterns | Successfully adapts patterns to new entities | High |
| Discovers patterns from existing code | Finds and reuses similar code without prompting | Medium |
| Learns from PR feedback | Doesn't repeat same mistakes | High |

**Gap Analysis**:

```mermaid
graph LR
    A[Current: Zero Knowledge<br/>Each Run] --> B[Gap: No Persistent Memory]
    B --> C[Solution: Skills +<br/>Context Injection]
    
    D[Current: Cannot Apply<br/>Patterns] --> E[Gap: No Pattern Library]
    E --> F[Solution: Pattern Catalog<br/>+ Examples]
    
    G[Current: Struggles with<br/>Complexity] --> H[Gap: No Deep Reasoning]
    H --> I[Solution: Extended Thinking<br/>for Complex Tasks]
    
    J[Current: Cannot Learn<br/>from Feedback] --> K[Gap: No Feedback Loop]
    K --> L[Solution: PR Analysis<br/>+ Skill Updates]
    
    style B fill:#FFB6C1
    style E fill:#FFB6C1
    style H fill:#FFB6C1
    style K fill:#FFB6C1
```

---

## PHASE 1: KNOWLEDGE TRANSFER ARCHITECTURE DESIGN

### Step 1.1: Design Skills Structure

**Objective**: Create optimal skill organization for your custom frameworks

**Recommended Skill Structure**:

```
/mnt/skills/user/
│
├── 00-codebase-core/
│   ├── SKILL.md                 # Core conventions, architecture overview
│   ├── naming-conventions.md
│   ├── file-organization.md
│   └── common-patterns.md
│
├── 01-rest-orm/
│   ├── SKILL.md                 # Main entry point - reads this first
│   ├── framework-overview.md    # What it is, why it exists
│   ├── quick-reference.md       # Cheat sheet for common tasks
│   │
│   ├── patterns/
│   │   ├── get-endpoints.md     # Complete pattern guide
│   │   ├── put-endpoints.md     # With examples and templates
│   │   ├── post-endpoints.md
│   │   ├── delete-endpoints.md
│   │   ├── foreign-fields.md    # Advanced feature
│   │   ├── query-parameters.md
│   │   └── error-handling.md
│   │
│   ├── examples/
│   │   ├── simple-crud.md       # Annotated complete examples
│   │   ├── complex-joins.md
│   │   ├── nested-updates.md
│   │   └── edge-cases.md
│   │
│   ├── templates/
│   │   ├── controller-template.cs
│   │   ├── model-template.cs
│   │   └── dto-template.cs
│   │
│   └── troubleshooting/
│       ├── common-mistakes.md
│       ├── debugging-guide.md
│       └── faq.md
│
├── 02-authentication/
│   └── SKILL.md
│
├── 03-data-validation/
│   └── SKILL.md
│
├── 04-business-logic/
│   └── SKILL.md
│
└── 99-ticket-workflows/
    ├── SKILL.md                 # How to process different ticket types
    ├── feature-workflow.md
    ├── bugfix-workflow.md
    └── refactor-workflow.md
```

**SKILL.md Template for REST ORM**:

```markdown
# Custom REST ORM Framework Guide

## Overview

This skill teaches Claude how to work with our proprietary REST ORM framework, which provides powerful features beyond standard REST APIs including automatic joins, foreign field queries, and nested updates.

## When to Use This Skill

Claude should read this skill when:
- Creating or modifying REST API endpoints
- Working with tickets tagged "API", "REST", or "endpoint"
- Any task involving `ApiController` classes
- Queries involving foreign field access (dot notation)

## Quick Start

For immediate task completion, see [Quick Reference](quick-reference.md).

For deep understanding, read in this order:
1. [Framework Overview](framework-overview.md) - Understand the architecture
2. [Common Patterns](patterns/) - Learn the specific patterns
3. [Examples](examples/) - See real implementations
4. [Templates](templates/) - Use these as starting points

## Core Concepts

### The Custom ORM Difference

Unlike Entity Framework or other ORMs, our REST ORM:

✅ Supports direct foreign field access in API calls:
   `GET /api/person/123?fields=name,company.name,company.address.city`

✅ Allows foreign field updates in PUT requests:
   ```json
   PUT /api/person/123
   {
     "name": "John Doe",
     "company": {
       "name": "New Company Name"
     }
   }
   ```
   This updates BOTH the person AND the related company.

✅ Uses `RestQueryBuilder<T>` instead of LINQ:
   ```csharp
   var result = new RestQueryBuilder<Person>()
       .SelectFields(fields)
       .Where(x => x.Id == id)
       .FirstOrDefault();
   ```

❌ Does NOT use Entity Framework patterns
❌ Does NOT require explicit Join() calls
❌ Does NOT use Include() or ThenInclude()

### Key Classes

- `RestQueryBuilder<T>` - Primary query interface
- `{Entity}ApiController` - Controller naming pattern
- `RestFieldParser` - Handles field selection logic
- `ForeignFieldResolver` - Handles dot-notation fields

## Task-Specific Guidance

### Creating a New GET Endpoint

👉 **See**: [patterns/get-endpoints.md](patterns/get-endpoints.md)

**What Claude should do**:
1. Create controller class: `{Entity}ApiController : ControllerBase`
2. Add GET method with Route: `[Route("api/{entity}/{id}")]`
3. Use `RestQueryBuilder<Entity>` for queries
4. Support `?fields=` parameter
5. Return 404 for not found, 200 with JSON for success

**Example**:
[Link to complete example]

### Creating a New PUT Endpoint

👉 **See**: [patterns/put-endpoints.md](patterns/put-endpoints.md)

**What Claude should do**:
1. Accept entity ID in route, JSON in body
2. Parse foreign field updates using `ForeignFieldResolver`
3. Update main entity and related entities
4. Return 200 with updated entity, or 404 if not found

### Working with Foreign Fields

👉 **See**: [patterns/foreign-fields.md](patterns/foreign-fields.md)

**Critical Pattern**:
- Dot notation in fields: `company.name` means "follow the company foreign key and get name field"
- Can be nested: `company.address.city`
- Updates also follow this pattern

## Common Mistakes to Avoid

❌ **Using Entity Framework syntax**
   ```csharp
   // WRONG
   var person = context.Persons
       .Include(p => p.Company)
       .ThenInclude(c => c.Address)
       .FirstOrDefault(p => p.Id == id);
   ```

✅ **Use RestQueryBuilder instead**
   ```csharp
   // CORRECT
   var person = new RestQueryBuilder<Person>()
       .SelectFields(new[] { "name", "company.name", "company.address.city" })
       .Where(p => p.Id == id)
       .FirstOrDefault();
   ```

❌ **Manual foreign key resolution**
   Don't try to manually follow foreign keys - the framework does this automatically

❌ **Ignoring field selection**
   Always respect the `?fields=` parameter - don't return all fields

## Decision Tree: Which Pattern to Use?

```mermaid
graph TD
    A[What operation?] --> B{Read or Write?}
    B -->|Read| C[GET endpoint pattern]
    B -->|Write| D{Create or Update?}
    
    D -->|Create| E[POST endpoint pattern]
    D -->|Update| F{Foreign fields?}
    
    F -->|Yes| G[PUT with foreign field pattern]
    F -->|No| H[Simple PUT pattern]
    
    C --> I{Foreign fields needed?}
    I -->|Yes| J[GET with foreign field pattern]
    I -->|No| K[Simple GET pattern]
    
    style G fill:#FFB6C1
    style J fill:#FFB6C1
```

## Validation Checklist

Before submitting code, Claude should verify:

✅ Uses `RestQueryBuilder<T>` (not Entity Framework)
✅ Controller inherits from `ControllerBase`
✅ Route follows pattern: `[Route("api/{entity}/...")]`
✅ Supports `?fields=` parameter for GET requests
✅ Handles foreign field dot-notation correctly
✅ Returns appropriate HTTP status codes
✅ Includes error handling
✅ Follows naming conventions
✅ Matches existing code style in codebase

## Getting Help

If Claude encounters a pattern not covered here:
1. Search codebase for similar implementations
2. Look in `/examples` folder for similar use cases
3. Check [troubleshooting guide](troubleshooting/common-mistakes.md)
4. If still unclear, mark PR as "needs human review" and explain what's unclear

## Related Skills

- [Codebase Core Conventions](../00-codebase-core/SKILL.md)
- [Authentication Patterns](../02-authentication/SKILL.md)
- [Data Validation](../03-data-validation/SKILL.md)

---

**Last Updated**: {DATE}
**Version**: 1.0
**Maintained By**: {Your Team}
```

### Step 1.2: Design Context Injection Strategy

**Objective**: Automatically inject the most relevant context for each ticket

**Intelligent Context Selection Algorithm**:

```python
class ContextBuilder:
    """Build optimal context for each ticket"""
    
    def __init__(self, codebase_path, skills_path):
        self.codebase = codebase_path
        self.skills = skills_path
        self.pattern_index = self._build_pattern_index()
    
    def _build_pattern_index(self):
        """Index all patterns for quick lookup"""
        index = {}
        # Index skills by keywords
        for skill in glob(f"{self.skills}/**/*.md"):
            keywords = self._extract_keywords(skill)
            index[skill] = keywords
        return index
    
    def get_context_for_ticket(self, ticket):
        """Get optimal context for ticket"""
        context = {
            'skills': [],
            'examples': [],
            'conventions': [],
            'related_code': []
        }
        
        # 1. Detect relevant skills based on ticket content
        relevant_skills = self._match_skills(ticket.description)
        context['skills'] = [self._read_skill(s) for s in relevant_skills[:2]]
        
        # 2. Find similar completed tickets
        similar = self._find_similar_tickets(ticket)
        context['examples'] = [self._get_pr_example(t) for t in similar[:3]]
        
        # 3. Find related code in codebase
        if self._is_modification_ticket(ticket):
            context['related_code'] = self._find_related_files(ticket)
        
        # 4. Always include core conventions
        context['conventions'] = self._read_skill('00-codebase-core/SKILL.md')
        
        return context
    
    def _match_skills(self, text):
        """Match skills based on ticket text"""
        scores = {}
        text_lower = text.lower()
        
        for skill_path, keywords in self.pattern_index.items():
            score = sum(1 for k in keywords if k in text_lower)
            if score > 0:
                scores[skill_path] = score
        
        # Return top skills by score
        return sorted(scores.keys(), key=lambda x: scores[x], reverse=True)
    
    def _find_similar_tickets(self, ticket):
        """Find similar completed tickets using embeddings or keywords"""
        # Implementation: Could use semantic search, keyword matching, etc.
        pass
    
    def format_for_prompt(self, context):
        """Format context into prompt structure"""
        sections = []
        
        if context['skills']:
            sections.append("# FRAMEWORK DOCUMENTATION\n")
            for skill in context['skills']:
                sections.append(skill['content'])
        
        if context['examples']:
            sections.append("\n# SIMILAR COMPLETED EXAMPLES\n")
            for i, example in enumerate(context['examples'], 1):
                sections.append(f"\n## Example {i}: Ticket #{example['ticket_id']}\n")
                sections.append(f"Requirement: {example['description']}\n")
                sections.append(f"Solution:\n```csharp\n{example['code']}\n```\n")
        
        if context['related_code']:
            sections.append("\n# RELATED CODE IN CODEBASE\n")
            for file_info in context['related_code']:
                sections.append(f"\n## {file_info['path']}\n")
                sections.append(f"```csharp\n{file_info['content']}\n```\n")
        
        sections.append("\n# CODEBASE CONVENTIONS\n")
        sections.append(context['conventions'])
        
        return "\n".join(sections)

# Usage in automation script
def process_ticket(ticket):
    context_builder = ContextBuilder('/path/to/codebase', '/mnt/skills/user')
    context = context_builder.get_context_for_ticket(ticket)
    
    system_prompt = f"""You are working on Azure DevOps ticket #{ticket.id}.

{context_builder.format_for_prompt(context)}

TASK:
{ticket.description}

INSTRUCTIONS:
1. Read the framework documentation above carefully
2. Follow the exact patterns shown in the examples
3. Ensure your code matches the conventions
4. If anything is unclear, look for similar code in the related files shown
5. Generate production-ready code that will pass code review

Generate the code now."""
    
    response = call_claude_api(system_prompt)
    return response
```

### Step 1.3: Design Progressive Learning System

**Objective**: Enable AI to improve over time by learning from feedback

**Learning Loop Architecture**:

```mermaid
graph TD
    A[Ticket Assigned] --> B[Generate Code with Current Knowledge]
    B --> C[Create PR]
    C --> D{PR Approved?}
    
    D -->|Yes ✅| E[Extract Success Pattern]
    D -->|No ❌| F[Analyze Feedback]
    
    E --> G[Update Pattern Examples]
    F --> H[Identify Gap in Knowledge]
    
    H --> I[Update Skill Documentation]
    I --> J[Add to Antipatterns]
    
    G --> K[Pattern Library Updated]
    J --> K
    
    K --> L[Next Ticket Uses Updated Knowledge]
    L --> A
    
    style E fill:#90EE90
    style F fill:#FFB6C1
    style K fill:#87CEEB
```

**Implementation: Feedback Analysis System**

```python
class FeedbackLearningSystem:
    """Learn from PR feedback to update skills"""
    
    def __init__(self, skills_path):
        self.skills_path = skills_path
    
    def analyze_pr_feedback(self, pr_id, ticket_id):
        """Analyze PR comments to identify learning opportunities"""
        pr = get_pr_details(pr_id)
        comments = pr.get_comments()
        
        # Classify feedback
        feedback_types = {
            'pattern_violation': [],
            'missing_feature': [],
            'incorrect_approach': [],
            'style_issue': [],
            'security_issue': []
        }
        
        for comment in comments:
            classification = self._classify_comment(comment)
            feedback_types[classification['type']].append({
                'comment': comment.text,
                'file': comment.file,
                'line': comment.line,
                'severity': classification['severity']
            })
        
        return feedback_types
    
    def _classify_comment(self, comment):
        """Classify type of feedback using Claude"""
        # Use Claude to classify feedback type
        response = call_claude_api(f"""
Classify this code review comment:

"{comment.text}"

Return JSON:
{{
    "type": "pattern_violation|missing_feature|incorrect_approach|style_issue|security_issue",
    "severity": "critical|high|medium|low",
    "pattern_involved": "name of pattern if applicable",
    "lesson": "what should be learned from this"
}}
""")
        return json.loads(response)
    
    def update_skills_from_feedback(self, feedback, ticket):
        """Update skill documentation based on feedback"""
        
        for feedback_type, items in feedback.items():
            if not items:
                continue
            
            # Critical and high severity feedback should update skills
            critical_items = [i for i in items if i['severity'] in ['critical', 'high']]
            
            if feedback_type == 'pattern_violation':
                self._update_pattern_guide(critical_items, ticket)
            
            elif feedback_type == 'incorrect_approach':
                self._add_to_antipatterns(critical_items, ticket)
            
            elif feedback_type == 'missing_feature':
                self._add_to_pattern_checklist(critical_items, ticket)
    
    def _update_pattern_guide(self, items, ticket):
        """Add clarification to pattern guide"""
        for item in items:
            pattern_file = self._identify_pattern_file(item)
            
            # Add to "Common Mistakes" section
            addition = f"""
### Mistake: {item['lesson']}

**What happened in Ticket #{ticket.id}**:
{item['comment']}

**Correct approach**:
[Extract correct code from final PR]

**Why this matters**: {self._explain_why(item)}
"""
            self._append_to_section(pattern_file, 'Common Mistakes', addition)
    
    def _add_to_antipatterns(self, items, ticket):
        """Add to antipatterns guide"""
        # Similar to above, but adds to troubleshooting/common-mistakes.md
        pass
    
    def _add_to_pattern_checklist(self, items, ticket):
        """Add missing items to validation checklist"""
        # Adds to the checklist section of relevant pattern
        pass

# Usage in code review script
def handle_pr_rejection(pr_id, ticket_id):
    """When PR is rejected, learn from it"""
    learner = FeedbackLearningSystem('/mnt/skills/user')
    
    feedback = learner.analyze_pr_feedback(pr_id, ticket_id)
    learner.update_skills_from_feedback(feedback, ticket_id)
    
    # Notify that skills were updated
    post_comment(pr_id, "I've updated my knowledge base based on this feedback. " 
                        "I'll apply these learnings to future tasks.")
```

---

## PHASE 2: IMPLEMENTATION PLAN

### Step 2.1: Initial Skill Creation (Week 1-2)

**Priority 1: REST ORM Skill** 🔥

**Day 1-3: Pattern Documentation**
- [ ] Document all REST ORM patterns
- [ ] Create quick reference guide
- [ ] Write framework overview
- [ ] Create decision tree for pattern selection

**Day 4-5: Example Collection**
- [ ] Find 5 best examples of each pattern in codebase
- [ ] Annotate examples with explanations
- [ ] Create "before/after" examples showing transformations
- [ ] Document edge cases

**Day 6-7: Template Creation**
- [ ] Create code templates for each pattern
- [ ] Add placeholders and instructions
- [ ] Test templates with manual code generation
- [ ] Create validation checklists

**Deliverables**:
✅ `/mnt/skills/user/01-rest-orm/SKILL.md` complete
✅ All pattern files created
✅ Examples documented
✅ Templates ready to use

**Priority 2: Codebase Conventions Skill**

**Day 8-10**:
- [ ] Document naming conventions
- [ ] Document file organization patterns
- [ ] Document common architectural patterns
- [ ] Create style guide

**Deliverables**:
✅ `/mnt/skills/user/00-codebase-core/SKILL.md` complete

### Step 2.2: Automation Script Updates (Week 2-3)

**Update Development Script**:

```python
# New version with skills and context injection

from anthropic import Anthropic
import json

class GhostwriterDevelopment:
    def __init__(self):
        self.anthropic = Anthropic()
        self.context_builder = ContextBuilder('/path/to/codebase', '/mnt/skills/user')
    
    def process_go_tickets(self):
        """Main cron job function"""
        tickets = self.get_go_tickets()
        
        for ticket in tickets:
            try:
                self.process_ticket(ticket)
            except Exception as e:
                self.handle_error(ticket, e)
    
    def process_ticket(self, ticket):
        """Process a single ticket"""
        # Check if PR already exists (for refinement cycles)
        existing_pr = self.get_pr_for_ticket(ticket.id)
        
        if existing_pr:
            self.refine_pr(existing_pr, ticket)
        else:
            self.create_new_pr(ticket)
    
    def create_new_pr(self, ticket):
        """Create new PR from scratch"""
        # Build context
        context = self.context_builder.get_context_for_ticket(ticket)
        
        # Determine if extended thinking needed
        use_extended_thinking = self.should_use_extended_thinking(ticket)
        
        # Generate code
        code = self.generate_code(
            ticket=ticket,
            context=context,
            extended_thinking=use_extended_thinking
        )
        
        # Create PR
        pr = self.create_pr_from_code(code, ticket)
        
        # Update ticket
        self.update_ticket_status(ticket.id, "Code Review")
        
        return pr
    
    def generate_code(self, ticket, context, extended_thinking=False):
        """Generate code using Claude"""
        
        # Build system prompt with context
        system_prompt = self._build_system_prompt(context)
        
        # Build message with ticket requirements
        user_message = f"""
# Ticket #{ticket.id}: {ticket.title}

## Requirements
{ticket.description}

## Acceptance Criteria
{ticket.acceptance_criteria}

## Instructions
1. Read all framework documentation provided above
2. Follow the exact patterns shown in the examples
3. Generate production-ready code that matches conventions
4. Include all necessary files (models, controllers, DTOs, tests)
5. Add comments explaining non-obvious code
6. Ensure code will pass security and quality review

Generate the complete implementation now.
"""
        
        # Call Claude API
        api_params = {
            "model": "claude-sonnet-4-5-20250929",
            "max_tokens": 16000,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_message}]
        }
        
        if extended_thinking:
            api_params["thinking"] = {
                "type": "enabled",
                "budget_tokens": 10000
            }
        
        response = self.anthropic.messages.create(**api_params)
        
        # Extract code from response
        code_files = self._parse_code_response(response.content)
        
        return code_files
    
    def _build_system_prompt(self, context):
        """Build comprehensive system prompt"""
        return f"""You are Ghostwriter, an expert software developer working in Azure DevOps.

# YOUR ROLE
You generate production-ready code for tickets assigned to you. Your code must:
- Be secure and follow security best practices
- Match the codebase conventions exactly
- Follow the framework patterns documented below
- Pass code review on the first submission
- Be well-commented and maintainable

{self.context_builder.format_for_prompt(context)}

# IMPORTANT REMINDERS
- NEVER use Entity Framework patterns with the custom REST ORM
- ALWAYS support the ?fields= parameter in GET endpoints
- ALWAYS handle foreign field dot-notation correctly
- ALWAYS include error handling
- ALWAYS follow the validation checklist

# OUTPUT FORMAT
Provide code in this format:

## File: path/to/file.cs
```csharp
[code here]
```

## File: path/to/another/file.cs
```csharp
[code here]
```

Include ALL necessary files (models, controllers, tests, etc.)
"""
    
    def should_use_extended_thinking(self, ticket):
        """Determine if ticket needs extended thinking"""
        indicators = [
            ticket.story_points > 5,
            'complex' in ticket.labels,
            'new feature' in ticket.type,
            len(ticket.description) > 1000,
            'architecture' in ticket.tags
        ]
        return sum(indicators) >= 2
    
    def refine_pr(self, pr, ticket):
        """Refine existing PR based on comments"""
        comments = pr.get_comments()
        
        # Learn from feedback
        learner = FeedbackLearningSystem('/mnt/skills/user')
        feedback = learner.analyze_pr_feedback(pr.id, ticket.id)
        
        # Build refinement prompt
        refinement_prompt = f"""
# PR Refinement Required

## Original Ticket
{ticket.description}

## Code Review Feedback
{self._format_feedback(comments)}

## Your Previous Code
{self._get_pr_diff(pr)}

## Instructions
Review the feedback carefully and make the necessary changes to address all concerns.
Follow the same framework patterns and conventions.
Explain what you changed and why.
"""
        
        # Generate refined code
        response = self.anthropic.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=16000,
            messages=[{"role": "user", "content": refinement_prompt}]
        )
        
        # Update PR
        self.update_pr_with_changes(pr, response)
        
        # Learn from feedback
        learner.update_skills_from_feedback(feedback, ticket)
```

### Step 2.3: Testing & Validation (Week 3-4)

**Test Plan**:

1. **Unit Test: Skill Reading**
   - Create test ticket mentioning "REST API"
   - Verify correct skill is selected
   - Verify skill content is included in prompt

2. **Integration Test: Simple Endpoint Creation**
   - Create ticket: "Add GET endpoint for Customer entity with fields: id, name, company.name"
   - Expected: Ghostwriter creates correct endpoint using REST ORM pattern
   - Verify: Code matches pattern guide, includes all required elements

3. **Integration Test: Complex Pattern**
   - Create ticket: "Add PUT endpoint for Order with support for updating order.customer.company.name"
   - Expected: Correct nested foreign field update implementation
   - Verify: Handles multi-level nesting correctly

4. **Learning Test: Feedback Loop**
   - Create PR with intentional mistake
   - Add review comment
   - Verify: Skill updated with antipattern
   - Verify: Next ticket doesn't repeat mistake

**Success Metrics**:

| Metric | Baseline | Target | Measurement |
|--------|----------|--------|-------------|
| First-time PR approval rate | 30% | 85% | % of PRs approved without changes |
| Average PR revision cycles | 3.5 | 1.2 | Mean revisions per ticket |
| Complex ticket success | 10% | 60% | % of high-complexity tickets completed autonomously |
| Pattern consistency | 40% | 95% | % of code matching documented patterns |
| Time to completion | 4 hours | 1.5 hours | Mean time from ticket assignment to PR creation |

### Step 2.4: Expansion to Other Frameworks (Week 5+)

**Once REST ORM skill is proven successful, replicate the process for**:

1. **Authentication Framework**
   - Pattern: Login flows, token management, authorization checks
   - Complexity: Medium
   - Priority: High

2. **Data Validation Framework**
   - Pattern: Input validation, business rules, error messages
   - Complexity: Medium
   - Priority: High

3. **Business Logic Patterns**
   - Pattern: Service layer, domain models, business rules
   - Complexity: High
   - Priority: Medium

4. **UI Component Patterns** (if applicable)
   - Pattern: Custom controls, data binding, state management
   - Complexity: Medium
   - Priority: Low

**For each new framework**:
- [ ] Create skill documentation
- [ ] Collect examples
- [ ] Create templates
- [ ] Update context injection logic
- [ ] Test with real tickets
- [ ] Measure improvement

---

## PHASE 3: ADVANCED OPTIMIZATION

### Step 3.1: Multi-Agent Orchestration

**Problem**: Some tickets require coordination across multiple systems

**Solution**: Create specialized sub-agents for different tasks

```mermaid
graph TD
    A[Main Ghostwriter Agent] --> B{Ticket Analysis}
    
    B -->|Simple CRUD| C[Direct Implementation]
    B -->|Complex Feature| D[Architect Agent]
    B -->|Refactoring| E[Refactor Agent]
    B -->|Bug Fix| F[Debug Agent]
    
    D --> G[Generate Architecture]
    G --> H[Task Breakdown]
    H --> I[Implement Agent 1: API]
    H --> J[Implement Agent 2: Business Logic]
    H --> K[Implement Agent 3: Database]
    
    I --> L[Integration Agent]
    J --> L
    K --> L
    
    L --> M[Create PR]
    
    style D fill:#FFB6C1
    style L fill:#87CEEB
```

**Implementation Approach**:

```python
class OrchestratorAgent:
    """Coordinates multiple specialized agents"""
    
    def __init__(self):
        self.agents = {
            'architect': ArchitectAgent(),
            'implementer': ImplementerAgent(),
            'reviewer': ReviewerAgent(),
            'integrator': IntegratorAgent()
        }
    
    def process_complex_ticket(self, ticket):
        """Multi-step process for complex tickets"""
        
        # Step 1: Architect creates high-level design
        architecture = self.agents['architect'].design(ticket)
        
        # Step 2: Break into subtasks
        subtasks = architecture.get_subtasks()
        
        # Step 3: Implement each subtask
        implementations = []
        for subtask in subtasks:
            impl = self.agents['implementer'].implement(
                subtask,
                architecture=architecture,
                context=self._get_context_for_subtask(subtask)
            )
            implementations.append(impl)
        
        # Step 4: Integrate implementations
        integrated = self.agents['integrator'].integrate(
            implementations,
            architecture=architecture
        )
        
        # Step 5: Self-review
        review = self.agents['reviewer'].review(integrated, ticket)
        
        # Step 6: Address review findings
        if review.has_issues():
            integrated = self.fix_issues(integrated, review)
        
        return integrated

class ArchitectAgent:
    """Designs high-level architecture for complex features"""
    
    def design(self, ticket):
        """Create architectural design"""
        prompt = f"""
You are a software architect. Design the high-level architecture for this feature.

TICKET: {ticket.description}

OUTPUT REQUIRED:
1. Component breakdown (what needs to be built)
2. File structure (where code will go)
3. Interface contracts (how components interact)
4. Implementation order (what to build first)
5. Risk areas (what could go wrong)

Use Mermaid diagrams to visualize the architecture.
"""
        response = call_claude_api(prompt, extended_thinking=True)
        return Architecture.from_response(response)

class ImplementerAgent:
    """Implements individual components"""
    
    def implement(self, subtask, architecture, context):
        """Implement a single component"""
        # Uses skills and context like main agent
        # But focused on single component
        pass
```

### Step 3.2: Codebase Understanding Enhancement

**Problem**: AI needs better understanding of existing codebase structure

**Solution**: Create codebase map and relationship graph

```python
class CodebaseMapper:
    """Build comprehensive map of codebase for AI context"""
    
    def __init__(self, codebase_path):
        self.path = codebase_path
        self.graph = self._build_dependency_graph()
        self.embeddings = self._build_embeddings()
    
    def _build_dependency_graph(self):
        """Map all code relationships"""
        graph = nx.DiGraph()
        
        # Parse all code files
        for file in self._find_code_files():
            # Extract imports/dependencies
            dependencies = self._extract_dependencies(file)
            
            # Add to graph
            graph.add_node(file, type=self._classify_file(file))
            for dep in dependencies:
                graph.add_edge(file, dep, type='depends_on')
        
        return graph
    
    def _build_embeddings(self):
        """Create semantic embeddings of code"""
        # Use Claude or embeddings API to create semantic index
        # Enables semantic search: "find code similar to X"
        pass
    
    def find_related_code(self, task_description):
        """Find code relevant to a task"""
        # 1. Semantic search based on task
        semantic_matches = self._semantic_search(task_description)
        
        # 2. Dependency analysis
        related_dependencies = []
        for match in semantic_matches:
            deps = nx.ancestors(self.graph, match)  # What this depends on
            dependents = nx.descendants(self.graph, match)  # What depends on this
            related_dependencies.extend(deps)
            related_dependencies.extend(dependents)
        
        # 3. Pattern matching
        if 'API' in task_description:
            similar_apis = self._find_similar_apis(task_description)
            semantic_matches.extend(similar_apis)
        
        return {
            'primary': semantic_matches[:5],
            'dependencies': related_dependencies[:10],
            'patterns': self._extract_patterns(semantic_matches)
        }
    
    def _find_similar_apis(self, task):
        """Find similar API implementations"""
        # Look for similar controller methods
        # Extract pattern and return as template
        pass
```

### Step 3.3: Continuous Skill Improvement

**Automated Skill Enhancement**:

```python
class SkillEvolutionSystem:
    """Automatically improve skills based on usage data"""
    
    def __init__(self):
        self.analytics = AnalyticsDB()
    
    def analyze_pattern_usage(self):
        """Analyze which patterns are used successfully"""
        # Track pattern usage over time
        pattern_stats = self.analytics.query("""
            SELECT 
                pattern_name,
                COUNT(*) as usage_count,
                AVG(first_time_approval) as approval_rate,
                AVG(revision_count) as avg_revisions
            FROM ticket_completions
            WHERE completed_date > DATE_SUB(NOW(), INTERVAL 30 DAY)
            GROUP BY pattern_name
        """)
        
        # Identify patterns that need improvement
        struggling_patterns = [
            p for p in pattern_stats 
            if p['approval_rate'] < 0.7 or p['avg_revisions'] > 2
        ]
        
        # Enhance skills for struggling patterns
        for pattern in struggling_patterns:
            self.enhance_pattern_skill(pattern)
    
    def enhance_pattern_skill(self, pattern):
        """Improve skill documentation for a pattern"""
        # Get all tickets using this pattern
        tickets = self.analytics.get_tickets_for_pattern(pattern['pattern_name'])
        
        # Analyze successful vs failed implementations
        successful = [t for t in tickets if t.first_time_approval]
        failed = [t for t in tickets if not t.first_time_approval]
        
        # Use Claude to analyze differences
        analysis = call_claude_api(f"""
Analyze why this pattern has low success rate.

PATTERN: {pattern['pattern_name']}

SUCCESSFUL IMPLEMENTATIONS:
{self._format_examples(successful)}

FAILED IMPLEMENTATIONS (with feedback):
{self._format_examples_with_feedback(failed)}

CURRENT SKILL DOCUMENTATION:
{self._read_pattern_skill(pattern['pattern_name'])}

TASK:
1. Identify what successful implementations did correctly
2. Identify common mistakes in failed implementations
3. Suggest improvements to skill documentation
4. Provide clearer examples
5. Add validation checklist items to prevent failures

OUTPUT:
Updated skill documentation in markdown format.
""", extended_thinking=True)
        
        # Update skill file
        self._update_skill_file(pattern['pattern_name'], analysis)
    
    def identify_missing_patterns(self):
        """Find patterns that should be documented but aren't"""
        # Analyze code review comments for recurring themes
        recurring_issues = self.analytics.query("""
            SELECT 
                comment_text,
                COUNT(*) as frequency
            FROM pr_comments
            WHERE comment_type = 'pattern_violation'
            GROUP BY comment_text
            HAVING frequency > 5
        """)
        
        # For each recurring issue, create new skill documentation
        for issue in recurring_issues:
            self.create_pattern_from_feedback(issue)
```

---

## PHASE 4: MEASUREMENT & OPTIMIZATION

### Step 4.1: Analytics Dashboard

**Track these metrics**:

```python
class GhostwriterAnalytics:
    """Track AI agent performance metrics"""
    
    def collect_metrics(self):
        return {
            # Success Metrics
            'first_time_approval_rate': self.calculate_first_time_approval_rate(),
            'average_revision_cycles': self.calculate_average_revisions(),
            'time_to_completion': self.calculate_time_to_completion(),
            'pattern_match_rate': self.calculate_pattern_match_rate(),
            
            # Complexity Metrics
            'max_complexity_handled': self.find_max_complexity_completed(),
            'complexity_success_curve': self.plot_success_by_complexity(),
            
            # Learning Metrics
            'patterns_learned': self.count_patterns_in_skills(),
            'feedback_incorporation_rate': self.measure_feedback_learning(),
            
            # Efficiency Metrics
            'cost_per_ticket': self.calculate_cost_per_ticket(),
            'human_review_time_saved': self.calculate_time_savings(),
            
            # Quality Metrics
            'security_issues_found': self.count_security_issues(),
            'bug_escape_rate': self.measure_bug_escapes(),
        }
    
    def generate_report(self):
        """Weekly improvement report"""
        metrics = self.collect_metrics()
        
        report = f"""
# Ghostwriter Performance Report
Week of {self.current_week()}

## Summary
- Tickets Completed: {metrics['tickets_completed']}
- First-Time Approval Rate: {metrics['first_time_approval_rate']}% 
  (Target: 85%, Previous: {metrics['previous_approval_rate']}%)
- Average Time to Completion: {metrics['time_to_completion']} hours
  (Target: 1.5h, Previous: {metrics['previous_time']}h)

## Improvements This Week
{self.list_improvements()}

## Areas for Focus
{self.identify_weak_areas()}

## Pattern Performance
{self.pattern_performance_table()}

## Recommended Actions
{self.generate_recommendations()}
"""
        return report
```

### Step 4.2: Continuous Optimization Loop

```mermaid
graph TD
    A[Week N Performance] --> B[Analyze Metrics]
    B --> C{Performance Goals Met?}
    
    C -->|Yes ✅| D[Maintain & Monitor]
    C -->|No ❌| E[Identify Weak Patterns]
    
    E --> F[Enhance Skill Documentation]
    E --> G[Add More Examples]
    E --> H[Refine Context Injection]
    
    F --> I[Deploy Updates]
    G --> I
    H --> I
    
    I --> J[Week N+1 Performance]
    J --> B
    
    D --> K[Expand to New Patterns]
    K --> J
    
    style C fill:#FFB6C1
    style I fill:#90EE90
```

---

## IMPLEMENTATION ROADMAP

### Quick Wins (Week 1-2)
🎯 **Goal**: Get first working skill deployed

- [ ] Day 1-2: Document REST ORM GET endpoint pattern
- [ ] Day 3-4: Create 5 annotated examples
- [ ] Day 5: Create SKILL.md for REST ORM
- [ ] Day 6: Test with simple ticket manually
- [ ] Day 7: Deploy to production automation
- [ ] Day 8-10: Monitor first 10 tickets using skill
- [ ] Day 11-14: Refine based on results

**Success Metric**: 70%+ first-time approval for GET endpoints

### Foundation Building (Week 3-4)
🎯 **Goal**: Complete REST ORM skill + context injection

- [ ] Week 3: Document all REST ORM patterns (GET, PUT, POST, DELETE, foreign fields)
- [ ] Week 3: Implement context injection in automation script
- [ ] Week 4: Implement feedback learning system
- [ ] Week 4: Create codebase conventions skill
- [ ] Week 4: Run 20+ tickets through system
- [ ] Week 4: Measure and optimize

**Success Metric**: 80%+ first-time approval for all REST endpoints

### Scale & Expand (Week 5-8)
🎯 **Goal**: Add 3 more framework skills + optimization

- [ ] Week 5: Authentication framework skill
- [ ] Week 6: Data validation framework skill
- [ ] Week 7: Business logic patterns skill
- [ ] Week 8: Implement multi-agent orchestration
- [ ] Week 8: Deploy codebase mapper
- [ ] Week 8: Set up analytics dashboard

**Success Metric**: 85%+ first-time approval, handle complexity 8+ tickets

### Advanced Capabilities (Week 9-12)
🎯 **Goal**: Autonomous learning and complex features

- [ ] Week 9: Implement automated skill enhancement
- [ ] Week 10: Deploy pattern discovery system
- [ ] Week 11: Enable multi-agent for complex tickets
- [ ] Week 12: Optimize and measure ROI

**Success Metric**: 90%+ first-time approval, handle any ticket type

---

## DECISION FRAMEWORK

### When to Use Each Approach

```mermaid
graph TD
    A[New Capability Needed] --> B{How standardized<br/>is the pattern?}
    
    B -->|Highly standardized| C[Create Skill]
    B -->|Varies by context| D[Use Context Injection]
    B -->|Needs deep reasoning| E[Enable Extended Thinking]
    
    C --> F{How frequently used?}
    F -->|Very frequent| G[Add to main SKILL.md]
    F -->|Occasional| H[Create separate pattern file]
    
    D --> I{Pattern discoverable<br/>in codebase?}
    I -->|Yes| J[Use example-based injection]
    I -->|No| K[Combine with skill]
    
    E --> L{Pattern documented?}
    L -->|Yes| M[Skill + Extended Thinking]
    L -->|No| N[Extended Thinking + Examples]
    
    style C fill:#90EE90
    style D fill:#87CEEB
    style E fill:#FFB6C1
```

### Pattern Classification Guide

| Pattern Characteristic | Recommended Approach | Implementation |
|------------------------|----------------------|----------------|
| Highly standardized, frequently used | Skill with templates | Main SKILL.md + quick reference |
| Standardized, less frequent | Skill with examples | Separate pattern file |
| Variable, context-dependent | Context injection + examples | Dynamic example selection |
| Complex, requires reasoning | Extended thinking + skill | Enable extended thinking mode |
| Novel, not yet documented | Learning mode | Extended thinking + feedback loop |
| Discovered from codebase | Codebase mapper | Semantic search + pattern extraction |

---

## TROUBLESHOOTING GUIDE

### Common Issues & Solutions

#### Issue 1: AI Not Reading Skills
**Symptom**: Code doesn't follow documented patterns
**Diagnosis**:
```python
# Check if skill was included in prompt
def verify_skill_inclusion(prompt, skill_name):
    return skill_name in prompt
```
**Solutions**:
- Ensure skill path is correct in MCP
- Verify skill is being loaded in context builder
- Add explicit instruction to read skill in system prompt
- Check skill file size (might be truncated if too large)

#### Issue 2: Patterns Not Consistently Applied
**Symptom**: Sometimes correct, sometimes not
**Diagnosis**: Pattern examples may be ambiguous or contradictory
**Solutions**:
- Review pattern documentation for clarity
- Add negative examples (antipatterns)
- Strengthen validation checklist
- Add decision tree for when to use pattern

#### Issue 3: Too Many False Starts
**Symptom**: AI generates code, then has to completely redo it
**Diagnosis**: Insufficient planning/architecture phase
**Solutions**:
- Enable extended thinking for complex tickets
- Add architecture planning step
- Require design document before coding
- Use multi-agent approach with architect agent

#### Issue 4: Context Window Overflow
**Symptom**: Skill documentation too large to fit in context
**Diagnosis**: Trying to include too much information
**Solutions**:
- Create tiered skill structure (quick ref vs. full docs)
- Use dynamic skill selection (only relevant parts)
- Compress examples (link to codebase instead of full inclusion)
- Split into multiple smaller skills

#### Issue 5: Not Learning from Feedback
**Symptom**: Same mistakes repeated across tickets
**Diagnosis**: Feedback learning system not working
**Solutions**:
- Verify feedback analysis is running
- Check if skills are being updated
- Ensure updated skills are being loaded
- Review skill update logic for bugs

---

## SUCCESS METRICS & ROI

### Key Performance Indicators

**Development Efficiency**:
- **Tickets Completed Autonomously**: Target 70% of assigned tickets
- **First-Time Approval Rate**: Target 85%
- **Average Revision Cycles**: Target ≤1.5
- **Time to Completion**: Target 1.5 hours (vs 4+ hours manual)

**Code Quality**:
- **Pattern Compliance**: Target 95%
- **Security Issues**: Target <1 per 10 tickets
- **Bug Escape Rate**: Target <5%
- **Code Review Comments**: Target <3 per PR

**Learning & Improvement**:
- **Patterns Documented**: Target 20+ in 3 months
- **Feedback Incorporation**: Target 90% of critical feedback
- **Complexity Threshold**: Increase by 20% per quarter
- **Skill Updates**: Target 2+ improvements per week

### ROI Calculation

**Cost Savings**:
```
Assumptions:
- Developer hourly rate: $75/hr
- Average ticket time (manual): 4 hours = $300
- Average ticket time (AI + review): 0.5 hours = $37.50
- Savings per ticket: $262.50

Monthly volume: 50 tickets
Monthly savings: $13,125
Annual savings: $157,500

ROI after implementation costs:
- Setup time: 160 hours ($12,000)
- Ongoing maintenance: 10 hours/month ($750/month)
- API costs: ~$500/month

Net annual savings: ~$140,000
ROI: 1,167% in first year
```

**Quality Improvements**:
- Reduced bug escape rate: 20% → 5% (75% improvement)
- Faster time to production: 2 weeks → 1 week
- More consistent code quality
- Better documentation via automated pattern learning

---

## CONCLUSION & NEXT STEPS

### Immediate Actions (This Week)

1. **Read Through Skills Documentation**: Brian should familiarize himself with Claude Skills
2. **Create First Skill**: Start with REST ORM GET endpoint pattern
3. **Test Manually**: Test the skill with Claude.ai before automating
4. **Deploy to One Ticket**: Run through automation with monitoring
5. **Iterate Based on Results**: Refine and expand

### Long-term Vision

**3 Month Goal**: 
- REST ORM fully documented
- 3 additional framework skills created
- 70%+ autonomous completion rate
- Feedback learning system operational

**6 Month Goal**:
- All major frameworks documented
- 85%+ autonomous completion rate
- Multi-agent orchestration for complex features
- Self-improving skill system

**12 Month Goal**:
- Ghostwriter handles 90%+ of tickets autonomously
- Continuous learning from codebase
- Proactive pattern discovery
- AI pair programming for complex features

### Key Success Factors

✅ **Start Small**: Begin with one well-documented pattern
✅ **Measure Everything**: Track metrics from day one
✅ **Iterate Quickly**: Weekly refinement cycles
✅ **Learn from Failures**: Every PR rejection improves the system
✅ **Keep Skills Updated**: Living documentation that evolves
✅ **Invest in Examples**: High-quality examples are worth their weight in gold
✅ **Think Long-term**: Building the knowledge base is an investment

### Getting Help

**Resources**:
- Claude Skills Documentation: https://docs.claude.com/en/docs/build-with-claude/claude-skills
- Claude API Documentation: https://docs.claude.com/
- MCP Documentation: [Link to Azure DevOps MCP docs]
- This Framework: Use as ongoing reference and checklist

**Support**:
- Internal: Your AI/Claude team
- Anthropic: support@anthropic.com for technical questions
- Community: Claude Discord/Forums for best practices

---

**Framework Version**: 1.0  
**Created**: {DATE}  
**For**: Brian's Azure DevOps AI Automation System  
**Maintained By**: {Your Team}

---

## APPENDIX: EXAMPLE SKILL FILE

See below for a complete example of what a production-ready skill file looks like:

```markdown
# REST ORM Quick Reference

## GET Endpoint Pattern

### Controller Template
```csharp
[ApiController]
[Route("api/[controller]")]
public class {Entity}Controller : ControllerBase
{
    [HttpGet("{id}")]
    public IActionResult Get(string id, [FromQuery] string fields)
    {
        var builder = new RestQueryBuilder<{Entity}>();
        
        var fieldList = fields?.Split(',') ?? new[] { "*" };
        builder.SelectFields(fieldList);
        
        var result = builder
            .Where(x => x.Id == id)
            .FirstOrDefault();
            
        if (result == null)
            return NotFound();
            
        return Ok(result);
    }
}
```

### Checklist
✅ Inherits from ControllerBase
✅ Route: `[Route("api/[controller]")]`
✅ Uses RestQueryBuilder<T>
✅ Supports ?fields= parameter
✅ Returns 404 for not found
✅ Returns 200 with entity for success

### Common Mistakes
❌ Using Entity Framework: `context.{Entity}.Include(x => x.Related)`
✅ Use RestQueryBuilder: `new RestQueryBuilder<{Entity}>()`

❌ Manual field filtering: `if (fields.Contains("name")) { ... }`
✅ Use SelectFields: `builder.SelectFields(fieldList)`

## PUT Endpoint Pattern

[Similar comprehensive documentation]

## Foreign Fields

[Complete guide to foreign field syntax and usage]
```

This comprehensive framework gives Brian everything he needs to transform his AI automation system from struggling with custom frameworks to mastering them autonomously. The key is starting small, measuring everything, and iterating quickly based on real results.

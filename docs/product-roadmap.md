# Space Mesh — Product Roadmap & Flow Diagrams

## 1. High-Level Product Architecture

```mermaid
graph TB
    subgraph "User Input"
        A[Photo / Image Upload]
        B[Manual Item Placement]
        C[Room Template Selection]
    end

    subgraph "AI Pipeline"
        D[Tripo3D / Meshy API]
        E[3D Mesh .glb/.obj]
        F[Python Voxelizer]
        G[Voxel JSON]
    end

    subgraph "Core Engine (Three.js)"
        H[Isometric Scene]
        I[Space A - Room Shell]
        J[Item Manager - Multi-item]
        K[Collision & Sliding System]
        L[Camera Controller]
    end

    subgraph "Output & Monetization"
        M[360° GIF / MP4 Export]
        N[Screenshot / Share]
        O[Affiliate Product Links]
        P[B2B Embed Widget / API]
    end

    A --> D --> E --> F --> G --> J
    B --> J
    C --> I
    I --> H
    J --> H
    K --> H
    L --> H
    H --> M
    H --> N
    J --> O
    H --> P
```

## 2. Development Phases Flow

```mermaid
flowchart LR
    subgraph "Phase 1: Core Engine"
        P1A[Multi-item Management]
        P1B[Camera Controls]
        P1C[Undo/Redo Stack]
    end

    subgraph "Phase 2: AI Pipeline"
        P2A[Photo → Mesh API]
        P2B[Auto Voxelization]
        P2C[Item Library]
        P2D[Room Templates]
    end

    subgraph "Phase 3: Export & Revenue"
        P3A[360° Export]
        P3B[Screenshot/Share]
        P3C[User Accounts]
        P3D[Subscription Billing]
    end

    subgraph "Phase 4: E-commerce"
        P4A[Item Affiliate Links]
        P4B[Product Catalog Search]
        P4C[In-scene Shopping UX]
    end

    subgraph "Phase 5: Scale"
        P5A[Space B - Macro Env]
        P5B[B2B API/Plugin]
        P5C[Real-time Collaboration]
    end

    P1A --> P1B --> P1C
    P1C --> P2A --> P2B --> P2C --> P2D
    P2D --> P3A --> P3B --> P3C --> P3D
    P3D --> P4A --> P4B --> P4C
    P4C --> P5A --> P5B --> P5C
```

## 3. Data Pipeline Flow (AI → Render)

```mermaid
flowchart TD
    INPUT["User uploads photo (2D image)"]
    API["AI API (Tripo3D / Meshy / InstantMesh)"]
    MESH["3D Mesh file (.glb / .obj)"]
    VOXEL["Python voxelizer.py"]
    JSON["Voxel JSON (coordinates + colors)"]
    FETCH["Browser Fetch API"]
    PARSE["Parse JSON → InstancedMesh"]
    RENDER["Render in Isometric Scene"]
    SNAP["Grid Snap + Collision Check"]
    PLACE["Item placed in Space A"]

    INPUT --> API
    API --> MESH
    MESH --> VOXEL
    VOXEL --> JSON
    JSON --> FETCH
    FETCH --> PARSE
    PARSE --> RENDER
    RENDER --> SNAP
    SNAP --> PLACE
```

## 4. User Interaction Flow (Editor UX)

```mermaid
flowchart TD
    START([User opens app])
    SELECT_ROOM[Select Room Template / Custom Size]
    LOAD_ROOM[Load Space A Room Shell]

    ADD_ITEM{Add item?}
    UPLOAD[Upload Photo → AI Voxelize]
    LIBRARY[Browse Item Library]
    ITEM_PLACED[Item placed in room]

    DRAG[Drag item on grid]
    COLLIDE{Collision?}
    SLIDE[Slide along obstacle]
    MOVE[Move to new position]
    ROTATE[Rotate item 90°]

    EXPORT{Export?}
    GIF[360° GIF/MP4 - Paid]
    SCREENSHOT[Screenshot - Free with watermark]
    SHARE[Share link]

    SHOP{Shop?}
    AFFILIATE[View product link]
    BUY[Redirect to store - Affiliate commission]

    START --> SELECT_ROOM --> LOAD_ROOM
    LOAD_ROOM --> ADD_ITEM
    ADD_ITEM -->|Upload photo| UPLOAD --> ITEM_PLACED
    ADD_ITEM -->|From library| LIBRARY --> ITEM_PLACED
    ITEM_PLACED --> DRAG
    DRAG --> COLLIDE
    COLLIDE -->|Yes| SLIDE --> DRAG
    COLLIDE -->|No| MOVE --> DRAG
    ITEM_PLACED --> ROTATE --> DRAG

    ITEM_PLACED --> EXPORT
    EXPORT -->|GIF| GIF
    EXPORT -->|PNG| SCREENSHOT
    EXPORT -->|Link| SHARE

    ITEM_PLACED --> SHOP
    SHOP --> AFFILIATE --> BUY
```

## 5. Revenue Model Flow

```mermaid
flowchart TD
    subgraph "B2C Freemium"
        FREE[Free Tier]
        FREE_FEAT["- Basic room editor\n- 3 items max\n- Watermarked export"]
        PAID[Pro Tier - $9.99/mo]
        PAID_FEAT["- AI photo → voxel\n- Unlimited items\n- HD 360° export\n- No watermark"]
    end

    subgraph "Affiliate E-commerce"
        LINK[Product links on items]
        CLICK[User clicks to buy]
        COMMISSION["Commission 3-10%"]
    end

    subgraph "B2B API/Plugin"
        API_ACCESS[API Key access]
        EMBED[Iframe embed widget]
        WHITE_LABEL[White-label for brands]
        B2B_REV["$49-499/mo per client"]
    end

    FREE --> FREE_FEAT
    FREE -->|Upgrade| PAID --> PAID_FEAT
    LINK --> CLICK --> COMMISSION
    API_ACCESS --> B2B_REV
    EMBED --> B2B_REV
    WHITE_LABEL --> B2B_REV
```

## 6. Technical Stack Overview

```mermaid
graph TD
    subgraph "Frontend"
        THREE[Three.js - 3D Engine]
        UI[HTML/CSS - Glassmorphic UI]
        STATE[State Manager - Items/Room/Camera]
    end

    subgraph "Backend (Future)"
        AUTH[Auth - Firebase/Supabase]
        STORE[Cloud Storage - Voxel JSONs]
        BILLING[Stripe - Subscriptions]
        QUEUE[Job Queue - AI Processing]
    end

    subgraph "AI Services"
        TRIPO[Tripo3D API]
        MESHY[Meshy API]
        LOCAL[InstantMesh - Self-hosted]
    end

    subgraph "Data"
        VOXEL_DB[(Voxel Item Library)]
        USER_DB[(User Accounts)]
        ROOM_DB[(Room Templates)]
    end

    THREE --> STATE
    UI --> STATE
    STATE --> AUTH
    AUTH --> USER_DB
    STORE --> VOXEL_DB
    QUEUE --> TRIPO
    QUEUE --> MESHY
    QUEUE --> LOCAL
    BILLING --> USER_DB
    ROOM_DB --> THREE
```

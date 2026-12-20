# Architecture

Architecture-level decisions for the Precilayer MES. For UI conventions see
[ui-standards.md](./ui-standards.md); for auth/RBAC see [permissions.md](./permissions.md).

## Technical implementation

The backend is an Express.js application written in TypeScript, following an MVC
architecture. MongoDB with Mongoose handles data persistence. Authentication is
managed by Passport.js with a local strategy and `express-session`, storing
sessions in MongoDB. Passwords are secured using Node.js's crypto module. File
uploads leverage AWS S3 via `multer-s3` and `@aws-sdk/client-s3`, storing files
in the `precilayer-mes-system-files` S3 bucket with an organized folder
structure. Downloads use time-limited signed URLs (1-hour expiry). The API is
RESTful, modular, and incorporates role-based access control.

## System design choices

### Database Design
MongoDB with Mongoose, centralizing models for key entities. Mongoose models for
the Preci module live in `server/modules/preci/models/`.

### MVC Architecture
Clear separation of concerns with dedicated components (models, routes,
services, controllers, middleware) under `server/modules/preci/`.

### File Management
AWS S3-based file storage with structured key paths and signed URLs for
downloads. Files are stored in the `precilayer-mes-system-files` bucket; download
links are time-limited signed URLs (1-hour expiry).

### Workflow Management
Predefined multi-stage project workflows with real-time status and audit trails.
See [modules/workflow-automation.md](./modules/workflow-automation.md).

### Shop Floor Operations
Enhanced job order creation, resource management, WIP board, scheduling, and
kiosk-style time tracking.

## Database changes & migrations

- Add the necessary Drizzle/Mongoose models and relations and update the storage
  layer to reflect changes.
- One-shot data migrations and production re-run requirements are tracked in
  [migrations/README.md](./migrations/README.md).

## External dependencies

- **express**: Backend web application framework.
- **mongodb / mongoose**: Database and ODM.
- **passport**: Authentication middleware.
- **react**: Frontend UI library.
- **vite**: Build tool and development server.
- **typescript**: Language for type safety.
- **@radix-ui/react-***: Unstyled UI primitives.
- **@tanstack/react-query**: Server state management.
- **wouter**: Lightweight client-side routing.
- **tailwindcss**: Utility-first CSS framework.
- **react-hook-form**: Form management with validation.
- **zod**: Schema validation.
- **date-fns**: Date manipulation.
- **multer / multer-s3**: File upload handling.
- **@aws-sdk/client-s3 / @aws-sdk/s3-request-presigner**: AWS S3 SDK for file operations and signed URLs.
- **express-session / connect-mongo**: Session management and MongoDB store.
- **xlsx**: Excel file generation for report exports.
- **Zoho Books**: For syncing Items, Customers, and Suppliers (read-only). See [integrations/zoho-books.md](./integrations/zoho-books.md).

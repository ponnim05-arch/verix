import type { RouteObject } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { Library } from "@/screens/Library";
import { Overview } from "@/screens/Overview";
import { Processing } from "@/screens/Processing";
import { Recovery } from "@/screens/Recovery";
import { Reports } from "@/screens/Reports";
import { Results } from "@/screens/Results";
import { Review } from "@/screens/Review";
import { Upload } from "@/screens/Upload";

export const routes: RouteObject[] = [
  {
    element: <AppShell />,
    children: [
      { path: "/", element: <Overview /> },
      { path: "/upload", element: <Upload /> },
      { path: "/documents", element: <Library /> },
      { path: "/documents/:id/processing", element: <Processing /> },
      { path: "/documents/:id/results", element: <Results /> },
      { path: "/documents/:id/recovery", element: <Recovery /> },
      { path: "/review", element: <Review /> },
      { path: "/reports", element: <Reports /> },
    ],
  },
];

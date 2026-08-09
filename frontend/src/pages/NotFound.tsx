/** Friendly 404 fallback. */

import { Link } from "react-router-dom";
import { Button, Card, PageShell } from "@/components";
import { routes } from "@/routes";

export function NotFound() {
  return (
    <PageShell title="Hmm, that page wandered off 🧭">
      <Card animated className="space-y-4 text-center">
        <p className="text-lg text-slate-600">
          Let's head back somewhere friendly.
        </p>
        <Link to={routes.home}>
          <Button fullWidth>Take me home</Button>
        </Link>
      </Card>
    </PageShell>
  );
}

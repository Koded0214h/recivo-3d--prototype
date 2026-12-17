import { Link } from "react-router";

export function Logo() {
  return (
    <Link to="/" className="inline-flex items-center gap-2 text-xl font-bold tracking-tight">
      <img src="/logo.svg" alt="" className="size-8" />
      Recivo
    </Link>
  );
}

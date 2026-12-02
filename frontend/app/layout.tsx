import type { Metadata } from "next";
import "./styles.css";
import "./workspace.css";
export const metadata: Metadata = {
  title: "ProjectXRS · Decision workspace",
  description:
    "Knowledge-grounded project management decisions and controlled research evaluation.",
};
export default function Layout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

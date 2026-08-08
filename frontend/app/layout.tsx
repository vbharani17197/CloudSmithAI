import "./globals.css";

export const metadata = {
  title: "CloudSmith AI",
  description: "Natural language to Terraform",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body style={{ fontFamily: "system-ui" }}>{children}</body>
    </html>
  );
}

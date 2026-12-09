export const metadata = {
  title: 'Broken WebApp',
  description: 'Test fixture for RepoScope webapp semantic rules',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
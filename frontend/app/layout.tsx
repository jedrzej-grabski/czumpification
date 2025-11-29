export const metadata = {
  title: 'Czumpification Dashboard',
  description: 'E-waste reduction telemetry and classification system',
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

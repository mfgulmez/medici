import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  CardFooter,
  CardValue,
} from '../Card';

describe('Card Component', () => {
  it('renders title and title action slot', () => {
    render(
      <Card title="Portföy Değeri" titleAction={<button>Detay</button>}>
        <CardValue subtitle="Son 30 gün">150.000 ₺</CardValue>
      </Card>
    );

    expect(screen.getByText('Portföy Değeri')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Detay' })).toBeInTheDocument();
    expect(screen.getByText('150.000 ₺')).toBeInTheDocument();
    expect(screen.getByText('Son 30 gün')).toBeInTheDocument();
  });

  it('renders without title if omitted', () => {
    render(<Card>Sade Kart</Card>);
    expect(screen.getByText('Sade Kart')).toBeInTheDocument();
  });

  it('merges custom className with default styles', () => {
    const { container } = render(<Card className="my-custom-card">Content</Card>);
    expect(container.firstChild).toHaveClass('my-custom-card');
  });

  it('renders CardHeader, CardTitle, CardDescription, CardContent, CardFooter, and CardValue without subtitle', () => {
    render(
      <Card>
        <CardHeader className="header-cls">
          <CardTitle className="title-cls">Başlık</CardTitle>
          <CardDescription className="desc-cls">Açıklama</CardDescription>
        </CardHeader>
        <CardContent className="body-cls">
          <CardValue>100 TL</CardValue>
        </CardContent>
        <CardFooter className="footer-cls">
          <span>Alt bilgi</span>
        </CardFooter>
      </Card>
    );
    expect(screen.getByText('Başlık')).toBeInTheDocument();
    expect(screen.getByText('Açıklama')).toBeInTheDocument();
    expect(screen.getByText('100 TL')).toBeInTheDocument();
    expect(screen.getByText('Alt bilgi')).toBeInTheDocument();
  });
});

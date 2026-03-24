# Cyphron Logo — Guia de Uso

## Arquivos incluídos

| Arquivo | Uso | Dimensões |
|---------|-----|-----------|
| `logo-vertical.svg` | Splash screen, documentos, apresentações | 400×460 |
| `logo-horizontal.svg` | Header, navbar, rodapé | 520×80 |
| `icon-512.svg` | App icon, favicon (source), avatar social | 512×512 |
| `CyphronLogo.jsx` | Componente React com todas as variantes | — |

## Paleta de cores

```
Orbit Navy:    #0A1024  (fundo principal)
Dark Surface:  #0D1630  (cards, containers)
Mid Navy:      #111E3A  (elementos secundários)
Electric Blue: #0066FF  (accent, chifre, olhos)
Light Blue:    #3388FF  (highlights)
Pale Blue:     #99CCFF  (brilho dos olhos)
```

## Como usar o componente React

```jsx
import CyphronLogo from './CyphronLogo';

// Horizontal (padrão) — para header/navbar
<CyphronLogo variant="horizontal" width={200} />

// Vertical — para splash screen ou login
<CyphronLogo variant="vertical" width={300} />

// Ícone — para favicon ou avatar
<CyphronLogo variant="icon" width={48} />
```

## Como usar os SVGs diretamente

```jsx
// Como imagem
<img src="/assets/logo-horizontal.svg" alt="Cyphron" width={200} />

// Como componente inline (Vite/Next.js)
import Logo from './logo-horizontal.svg?react';
<Logo className="h-10" />
```

## Regras de aplicação

- **Sempre** usar sobre fundo escuro (#0A1024 ou mais escuro)
- **Nunca** distorcer as proporções
- Manter área de respiro mínima de 1× a altura do chifre ao redor
- O chifre Electric Blue (#0066FF) é o elemento âncora — nunca mudar sua cor

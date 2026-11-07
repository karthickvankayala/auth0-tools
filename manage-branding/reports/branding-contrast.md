# Branding contrast review

Reviewed 2026-11-06. Source: branding.shared.yaml with shared defaults; production overrides are empty. Static configured-color audit, not a browser or full accessibility audit. No branding settings changed.

Normal text target: at least 4.5:1, including button labels and helper links. Source: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html

Organizations: 237. Button labels: {'FAIL': 115, 'PASS': 59, 'UNRESOLVED': 63}. Widget text: {'UNRESOLVED': 215, 'PASS': 22}.

Blank ratios mean inherited Auth0 colors or an unknown background, not a pass. Alpha button colors are composited over the configured widget background. Ratios are rounded for display; pass/fail uses unrounded values. Hover, focus, disabled states, images, input backgrounds, and rendered CSS must be checked separately.

## Failing button combinations

Recommendations below preserve the button background and change only its label. Recheck the button boundary and all interaction states separately.

| Button | Current text | Ratio | Suggested text | New ratio | Organizations |
|---|---|---:|---|---:|---|
| `#00abbb` | `#00abbb` | 1.00:1 | `#000000` | 7.54:1 | UEVO |
| `#00265c` | `#003366` | 1.16:1 | `#ffffff` | 14.67:1 | FPES |
| `#391538` | `#003366` | 1.24:1 | `#ffffff` | 15.69:1 | RYQB |
| `#1c458d` | `#003366` | 1.37:1 | `#ffffff` | 9.19:1 | PLIP |
| `#004c97` | `#003366` | 1.49:1 | `#ffffff` | 8.47:1 | DVFK |
| `#fdc82f` | `#ffffff` | 1.56:1 | `#000000` | 13.48:1 | ZBYU |
| `#ffc629` | `#ffffff` | 1.57:1 | `#000000` | 13.36:1 | MMFF |
| `#115678` | `#003366` | 1.58:1 | `#ffffff` | 8.00:1 | BBGU |
| `#f4c418` | `#ffffff` | 1.65:1 | `#000000` | 12.76:1 | CLBX |
| `#babfe8` | `#ffffff` | 1.79:1 | `#000000` | 11.71:1 | TFZU |
| `#73cee1` | `#ffffff` | 1.80:1 | `#000000` | 11.64:1 | ETEA |
| `#96c0e6` | `#ffffff` | 1.91:1 | `#000000` | 10.98:1 | CIFF |
| `#ffa929` | `#ffffff` | 1.92:1 | `#000000` | 10.96:1 | HEWI |
| `#51c7eb` | `#ffffff` | 1.96:1 | `#000000` | 10.72:1 | INRR |
| `#ffa500` | `#ffffff` | 1.98:1 | `#000000` | 10.63:1 | BALS |
| `#55c7dc` | `#ffffff` | 1.98:1 | `#000000` | 10.59:1 | MZJP |
| `#eaac25` | `#ffffff` | 2.01:1 | `#000000` | 10.43:1 | EOLR |
| `#f5a714` | `#ffffff` | 2.02:1 | `#000000` | 10.42:1 | JXPY |
| `#26d07c` | `#ffffff` | 2.02:1 | `#000000` | 10.40:1 | QAFC |
| `#8ac74e` | `#ffffff` | 2.03:1 | `#000000` | 10.36:1 | METP |
| `#02ccb9` | `#ffffff` | 2.03:1 | `#000000` | 10.34:1 | FPGA |
| `#8bc53f` | `#ffffff` | 2.07:1 | `#000000` | 10.16:1 | KMXG |
| `#fd9e0a` | `#ffffff` | 2.08:1 | `#000000` | 10.07:1 | JYVH |
| `#11c4d4` | `#ffffff` | 2.13:1 | `#000000` | 9.87:1 | LRIT |
| `#ff9933` | `#ffffff` | 2.13:1 | `#000000` | 9.86:1 | AMAB |
| `#3abeeb` | `#ffffff` | 2.15:1 | `#000000` | 9.74:1 | WOMD |
| `#c5af63` | `#ffffff` | 2.17:1 | `#000000` | 9.69:1 | ZNWD |
| `#51bce3` | `#ffffff` | 2.18:1 | `#000000` | 9.65:1 | FVPP |
| `#7bc143` | `#ffffff` | 2.20:1 | `#000000` | 9.55:1 | GZZH |
| `#6b49e5` | `#003366` | 2.23:1 | `#ffffff` | 5.66:1 | TQDO |
| `#20c0b0` | `#ffffff` | 2.28:1 | `#000000` | 9.23:1 | YXHG |
| `#f7901e` | `#ffffff` | 2.34:1 | `#000000` | 8.96:1 | ZUWQ |
| `#f3901d` | `#ffffff` | 2.38:1 | `#000000` | 8.82:1 | NMGM |
| `#dc9b14` | `#ffffff` | 2.40:1 | `#000000` | 8.74:1 | RVMI |
| `#00b5e5` | `#ffffff` | 2.40:1 | `#000000` | 8.74:1 | WOQX |
| `#04adff` | `#ffffff` | 2.49:1 | `#000000` | 8.43:1 | BCUJ, BSVB |
| `#f58220` | `#ffffff` | 2.59:1 | `#000000` | 8.10:1 | HZNR |
| `#f48300` | `#ffffff` | 2.60:1 | `#000000` | 8.09:1 | XZIR |
| `#29aae1` | `#ffffff` | 2.65:1 | `#000000` | 7.93:1 | VIMG |
| `#ffffff` | `#00a6eb` | 2.74:1 | `#000000` | 21.00:1 | AYGV |
| `#fd7223` | `#ffffff` | 2.76:1 | `#000000` | 7.61:1 | TKGV |
| `#48af4a` | `#ffffff` | 2.80:1 | `#000000` | 7.51:1 | VITU |
| `#ed1c24` | `#003366` | 2.88:1 | `#000000` | 4.79:1 | XZZR |
| `#fd6b0d` | `#ffffff` | 2.88:1 | `#000000` | 7.29:1 | TCGL |
| `#f76f02` | `#ffffff` | 2.90:1 | `#000000` | 7.23:1 | SSHR |
| `#019fe3` | `#ffffff` | 2.97:1 | `#000000` | 7.07:1 | PNCA |
| `#ff6124` | `#ffffff` | 3.00:1 | `#000000` | 6.99:1 | JQHU |
| `#009ede` | `#ffffff` | 3.02:1 | `#000000` | 6.95:1 | VGPG |
| `#bd6439` | `#003366` | 3.03:1 | `#000000` | 5.05:1 | STRY |
| `#eb6e1f` | `#ffffff` | 3.10:1 | `#000000` | 6.78:1 | BDSW |
| `#004c92` | `#00a6eb` | 3.13:1 | `#ffffff` | 8.57:1 | SVKT |
| `#f848c4` | `#ffffff` | 3.13:1 | `#000000` | 6.71:1 | DUUB |
| `#ff543f` | `#ffffff` | 3.19:1 | `#000000` | 6.59:1 | LBRB |
| `#3b95d1` | `#ffffff` | 3.28:1 | `#000000` | 6.41:1 | IPMW |
| `#1295e0` | `#ffffff` | 3.28:1 | `#000000` | 6.40:1 | ALJY, AMEW, AVDX, AZEY, BHWD, BWXG, DJOO, ENQG, FCLV, HGWJ, IVNC, JFAR, JSAL, KJDR, KQDS, LOVL, LWLE, MLCG, MQIZ, NRII, QFAV, SEDO, SSTI, TVLV, TVSE, UPNG, UQCA, VULA, WAVZ, XNQV, XUHH, YFOW, YFWJ, YMLH, YOAF, YUPL, YVVT, ZHGN, ZMFD |
| `#f1592a` | `#ffffff` | 3.39:1 | `#000000` | 6.20:1 | OHVF |
| `#6e8eb5` | `#ffffff` | 3.39:1 | `#000000` | 6.20:1 | NZEH |
| `#0294d0` | `#ffffff` | 3.42:1 | `#000000` | 6.15:1 | HXFR, JJPW, QDUP |
| `#876eff` | `#003366` | 3.42:1 | `#000000` | 5.71:1 | RYHR |
| `#0294d0` | `#003366` | 3.69:1 | `#000000` | 6.15:1 | FESK, MMHN |
| `#008fbe` | `#ffffff` | 3.70:1 | `#000000` | 5.67:1 | CCPR |
| `#e9501a` | `#ffffff` | 3.73:1 | `#000000` | 5.63:1 | HTYH |
| `#e55302` | `#ffffff` | 3.77:1 | `#000000` | 5.57:1 | NAZF |
| `#0088ce` | `#ffffff` | 3.88:1 | `#000000` | 5.41:1 | DWSH |
| `#e84820` | `#ffffff` | 3.90:1 | `#000000` | 5.38:1 | YYPD |
| `#c4820e` | `#333333` | 3.94:1 | `#000000` | 6.55:1 | TJES |
| `#63a040` | `#003366` | 3.98:1 | `#000000` | 6.63:1 | PBAK |
| `#ff0000` | `#ffffff` | 4.00:1 | `#000000` | 5.25:1 | LWES |
| `#d85251` | `#ffffff` | 4.00:1 | `#000000` | 5.25:1 | GUHX |
| `#d24e4b` | `#ffffff` | 4.26:1 | `#000000` | 4.93:1 | UBIR |
| `#ed1c24` | `#ffffff` | 4.38:1 | `#000000` | 4.79:1 | QIAH |
| `#ec1c1a` | `#ffffff` | 4.42:1 | `#000000` | 4.75:1 | ATMD |
| `#de3919` | `#ffffff` | 4.46:1 | `#000000` | 4.71:1 | TNRN |

## Widget and helper text

Only explicitly configured foreground/background pairs can be certified from YAML. Inherited text colors must be read from the target tenant theme and verified in the browser. Avoid assigning white widget text globally: the template also applies widget_text_color to inputs, secondary buttons, links, and MFA labels, which may have white backgrounds. Separate input text from widget text before changing dark widgets.

The CSV contains all 237 organizations, including passing and unresolved cases.

import {loadFont} from '@remotion/fonts';
import React from 'react';
import {
	AbsoluteFill,
	Easing,
	Img,
	interpolate,
	staticFile,
	useCurrentFrame,
	useVideoConfig,
} from 'remotion';

loadFont({family: 'Bebas', url: staticFile('fonts/BebasNeue-Regular.ttf')});
loadFont({
	family: 'Montserrat',
	url: staticFile('fonts/Montserrat-Variable.ttf'),
	weight: '100 900',
});

const CREAM = '#FFF3E0';
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const outExpo = Easing.out(Easing.exp);
const inCubic = Easing.in(Easing.cubic);

/** Entra y sale con opacidad; `out` es la duración de la salida. */
const useFade = (inFrames: number, out: number) => {
	const f = useCurrentFrame();
	const {durationInFrames: d} = useVideoConfig();
	return (
		interpolate(f, [0, inFrames], [0, 1], clamp) *
		interpolate(f, [d - out, d], [1, 0], clamp)
	);
};

/** Frase serena: las palabras aparecen una a una desde el desenfoque. */
export const Phrase: React.FC<{
	text: string;
	x: number;
	y: number;
	size?: number;
	weight?: number;
	align?: 'left' | 'center' | 'right';
	stagger?: number;
	shadow?: number;
}> = ({
	text,
	x,
	y,
	size = 66,
	weight = 400,
	align = 'center',
	stagger = 5,
	shadow = 0.6,
}) => {
	const f = useCurrentFrame();
	const {durationInFrames: d} = useVideoConfig();
	const out = useFade(1, 14);
	const shift = align === 'center' ? '-50%' : align === 'right' ? '-100%' : '0';
	return (
		<div
			style={{
				position: 'absolute',
				left: x,
				top: y,
				transform: `translate(${shift}, -50%)`,
				whiteSpace: 'nowrap',
				fontFamily: 'Montserrat',
				fontWeight: weight,
				fontSize: size,
				color: CREAM,
				opacity: out,
				letterSpacing: `${interpolate(f, [0, d], [0.005, 0.03])}em`,
				textShadow: `0 2px 24px rgba(10,8,20,${shadow}), 0 1px 4px rgba(10,8,20,${shadow * 0.7})`,
			}}
		>
			{text.split(' ').map((w, i) => {
				const p = interpolate(f - i * stagger, [0, 24], [0, 1], {
					...clamp,
					easing: outExpo,
				});
				return (
					<span
						key={w + String(i)}
						style={{
							display: 'inline-block',
							marginRight: '0.28em',
							opacity: p,
							transform: `translateY(${(1 - p) * 34}px)`,
							filter: p < 0.98 ? `blur(${(1 - p) * 10}px)` : undefined,
						}}
					>
						{w}
					</span>
				);
			})}
		</div>
	);
};

/** Título que emerge del mar por detrás de las rocas. */
export const Title: React.FC<{from: number}> = ({from}) => {
	const f = useCurrentFrame();
	const {durationInFrames: d} = useVideoConfig();
	const abs = from + f;
	const water = 800;
	return (
		<AbsoluteFill>
			<AbsoluteFill style={{clipPath: `inset(0 0 ${1080 - water}px 0)`}}>
				<div
					style={{
						position: 'absolute',
						width: '100%',
						top: 412,
						textAlign: 'center',
						fontFamily: 'Bebas',
						fontSize: 428,
						lineHeight: 1,
						letterSpacing: '0.012em',
						color: CREAM,
						whiteSpace: 'nowrap',
						opacity: interpolate(f, [d - 14, d], [1, 0], clamp),
						textShadow: '0 0 60px rgba(255,150,60,.45)',
					}}
				>
					{'IDA Y VUELTA'.split('').map((c, i) => {
						const p = interpolate(f - i * 1.4, [0, 26], [0, 1], {
							...clamp,
							easing: outExpo,
						});
						return (
							<span
								key={i}
								style={{
									display: 'inline-block',
									whiteSpace: 'pre',
									transform: `translateY(${(1 - p) * 460}px)`,
								}}
							>
								{c}
							</span>
						);
					})}
				</div>
			</AbsoluteFill>
			{abs >= 240 && abs < 372 ? (
				<Img
					src={staticFile(`media/fg/${String(abs).padStart(4, '0')}.webp`)}
					style={{position: 'absolute', width: 1920, height: 1080}}
				/>
			) : null}
		</AbsoluteFill>
	);
};

/** Palabra gigante que cae con el golpe, se vacía a contorno y se multiplica. */
export const Element: React.FC<{
	word: string;
	caption: string;
	size: number;
	accent: string;
}> = ({word, caption, size, accent}) => {
	const f = useCurrentFrame();
	const slam = interpolate(f, [0, 9], [1.9, 1], {...clamp, easing: outExpo});
	const drift = interpolate(f, [0, 60], [0, 0.05]);
	const outline = f >= 30;
	const hide = interpolate(f, [54, 62], [1, 0], {...clamp, easing: inCubic});
	const spread = interpolate(f, [30, 46], [0, 1], {...clamp, easing: outExpo});
	const cap = interpolate(f, [62, 78], [0, 1], {...clamp, easing: outExpo});
	const capOut = interpolate(f, [112, 120], [1, 0], clamp);
	const base: React.CSSProperties = {
		position: 'absolute',
		left: '50%',
		top: '50%',
		fontFamily: 'Bebas',
		fontSize: size,
		lineHeight: 0.8,
		whiteSpace: 'nowrap',
		letterSpacing: '0.01em',
	};
	return (
		<AbsoluteFill>
			{hide > 0
				? [-2, -1, 0, 1, 2].map((k) => {
						if (!outline && k !== 0) return null;
						const solid = !outline;
						return (
							<div
								key={k}
								style={{
									...base,
									transform: `translate(-50%, calc(-46% + ${k * spread * size * 0.8}px)) scale(${slam + drift})`,
									color: solid ? CREAM : 'transparent',
									WebkitTextStroke: solid
										? undefined
										: `${k === 0 ? 5 : 2.5}px ${k === 0 ? CREAM : accent}`,
									opacity:
										hide *
										(solid ? interpolate(f, [0, 3], [0, 1], clamp) : k === 0 ? 1 : 0.75),
									textShadow: solid ? '0 10px 70px rgba(0,0,0,.45)' : undefined,
									filter: solid ? undefined : 'drop-shadow(0 2px 10px rgba(10,10,40,.55))',
								}}
							>
								{word}
							</div>
						);
					})
				: null}
			{f >= 62 ? (
				<div
					style={{
						position: 'absolute',
						left: 120,
						bottom: 116,
						opacity: cap * capOut,
						color: CREAM,
						textShadow: '0 3px 26px rgba(0,0,0,.75), 0 1px 5px rgba(0,0,0,.6)',
						transform: `translateX(${(1 - cap) * -70}px)`,
					}}
				>
					<div style={{fontFamily: 'Bebas', fontSize: 150, lineHeight: 0.9}}>
						{word}
					</div>
					<div
						style={{
							height: 5,
							width: 150 * cap,
							background: accent,
							margin: '10px 0 20px',
						}}
					/>
					<div style={{fontFamily: 'Montserrat', fontWeight: 500, fontSize: 60}}>
						{caption}
					</div>
				</div>
			) : null}
		</AbsoluteFill>
	);
};

/** Pregunta en dos golpes: primera línea al entrar, segunda un compás después. */
export const Question: React.FC<{
	a: string;
	b: string;
	x: number;
	y: number;
	align?: 'left' | 'center';
	size?: number;
}> = ({a, b, x, y, align = 'center', size = 128}) => {
	const f = useCurrentFrame();
	const out = useFade(1, 10);
	return (
		<div
			style={{
				position: 'absolute',
				left: x,
				top: y,
				transform: `translate(${align === 'center' ? '-50%' : '0'}, -50%)`,
				textAlign: align,
				fontFamily: 'Bebas',
				fontSize: size,
				lineHeight: 0.98,
				color: CREAM,
				whiteSpace: 'nowrap',
				opacity: out,
				textShadow: '0 4px 40px rgba(30,10,20,.8), 0 2px 8px rgba(30,10,20,.6)',
			}}
		>
			{/* penumbra suave para que se lea sobre el cielo claro */}
			<div
				style={{
					position: 'absolute',
					inset: '-45% -30%',
					opacity: interpolate(f, [0, 12], [0, 1], clamp),
					background:
						'radial-gradient(closest-side, rgba(38,12,22,.62), rgba(38,12,22,.4) 45%, transparent)',
				}}
			/>
			{[a, b].map((t, i) => {
				const p = interpolate(f - i * 30, [0, 14], [0, 1], {
					...clamp,
					easing: outExpo,
				});
				return (
					<div key={t} style={{position: 'relative'}}>
						<div
							style={{
								opacity: p,
								transform: `translateX(${(1 - p) * (i ? 160 : -160)}px)`,
							}}
						>
							{t}
						</div>
					</div>
				);
			})}
		</div>
	);
};

/** Palabra suelta con golpe seco. */
export const Hit: React.FC<{
	word: string;
	size: number;
	x?: number;
	y?: number;
	outline?: boolean;
	pulse?: boolean;
}> = ({word, size, x = 960, y = 540, outline, pulse}) => {
	const f = useCurrentFrame();
	const {durationInFrames: d} = useVideoConfig();
	const s =
		interpolate(f, [0, 8], [1.6, 1], {...clamp, easing: outExpo}) +
		(pulse && f >= 15 ? 0.09 * Math.exp(-(f % 15) / 4) : 0);
	return (
		<div
			style={{
				position: 'absolute',
				left: x,
				top: y,
				transform: `translate(-50%, -46%) scale(${s})`,
				fontFamily: 'Bebas',
				fontSize: size,
				lineHeight: 0.8,
				whiteSpace: 'nowrap',
				color: outline ? 'transparent' : CREAM,
				WebkitTextStroke: outline ? `5px ${CREAM}` : undefined,
				opacity:
					interpolate(f, [0, 2], [0, 1], clamp) *
					interpolate(f, [d - 5, d], [1, 0], clamp),
				textShadow: outline ? undefined : '0 8px 60px rgba(20,8,16,.55)',
			}}
		>
			{word}
		</div>
	);
};

/** Cierre: el título sobre la línea que se apaga. */
export const EndTitle: React.FC = () => {
	const f = useCurrentFrame();
	const o = useFade(26, 26);
	return (
		<div
			style={{
				position: 'absolute',
				width: '100%',
				top: 392,
				textAlign: 'center',
				fontFamily: 'Bebas',
				fontSize: 170,
				lineHeight: 1,
				color: CREAM,
				opacity: o,
				letterSpacing: `${interpolate(f, [0, 90], [0.1, 0.15])}em`,
				textIndent: '0.12em',
				textShadow: '0 0 50px rgba(255,170,90,.35)',
			}}
		>
			IDA Y VUELTA
		</div>
	);
};

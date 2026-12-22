import React from 'react';
import {
	AbsoluteFill,
	Html5Audio,
	OffthreadVideo,
	Sequence,
	staticFile,
} from 'remotion';
import {Element, EndTitle, Hit, Phrase, Question, Title} from './texts';

/** Sequence por fotogramas absolutos [desde, hasta). 1 pulso = 15 fotogramas. */
const At: React.FC<{
	name: string;
	a: number;
	b: number;
	children: React.ReactNode;
}> = ({name, a, b, children}) => (
	<Sequence name={name} from={a} durationInFrames={b - a}>
		{children}
	</Sequence>
);

export const IdaYVuelta: React.FC = () => (
	<AbsoluteFill style={{backgroundColor: 'black'}}>
		<OffthreadVideo muted src={staticFile('media/plate.mp4')} />
		<Html5Audio src={staticFile('audio/mix.wav')} />

		<At name="Todo empieza" a={32} b={168}>
			<Phrase text="Todo empieza" x={960} y={478} size={74} weight={300} />
		</At>
		<At name="con una línea" a={78} b={168}>
			<Phrase text="con una línea." x={960} y={704} size={74} weight={300} />
		</At>
		<At name="Título" a={240} b={372}>
			<Title from={240} />
		</At>

		<At name="Agua" a={480} b={600}>
			<Element word="AGUA" caption="lo que nunca se detiene" size={820} accent="#7FD4FF" />
		</At>
		<At name="Piedra" a={600} b={720}>
			<Element word="PIEDRA" caption="lo que resiste" size={700} accent="#E8B79A" />
		</At>
		<At name="Fuego" a={720} b={840}>
			<Element word="FUEGO" caption="lo que enciende" size={760} accent="#FFD23F" />
		</At>
		<At name="Aire" a={840} b={960}>
			<Element word="AIRE" caption="lo que no se ve" size={860} accent="#FFFFFF" />
		</At>

		<At name="Mundo espejo" a={968} b={1076}>
			<Question a="¿Y si el cielo" b="también fuera mar?" x={960} y={540} />
		</At>
		<At name="Planeta" a={1092} b={1196}>
			<Question a="¿Y si el mundo" b="cupiera en tu mano?" x={90} y={850} align="left" size={116} />
		</At>
		<At name="Flor" a={1212} b={1306}>
			<Question a="¿Y si la luz" b="fuera una flor?" x={960} y={850} />
		</At>

		<At name="Noche 1" a={1338} b={1428}>
			<Phrase text="Cuando la luz se va," x={960} y={300} size={78} weight={300} />
		</At>
		<At name="Noche 2" a={1462} b={1566}>
			<Phrase text="alguien deja un faro encendido" x={960} y={300} size={78} weight={300} />
		</At>
		<At name="Noche 3" a={1600} b={1716}>
			<Phrase text="para que sepas volver." x={960} y={300} size={78} weight={300} />
		</At>

		<At name="Vuelta" a={1800} b={1860}>
			<Hit word="VUELTA" size={720} pulse />
		</At>
		<At name="Vuelta contorno" a={1860} b={1905}>
			<Hit word="VUELTA" size={720} outline pulse />
		</At>
		<At name="Ida (izquierda)" a={1924} b={1968}>
			<Hit word="IDA" size={300} x={480} y={300} />
		</At>
		<At name="Vuelta (derecha)" a={1939} b={1968}>
			<Hit word="VUELTA" size={300} x={1440} y={300} />
		</At>
		<At name="Dos vuelos" a={1980} b={2040}>
			<Question a="Dos vuelos," b="una misma luz" x={960} y={280} size={170} />
		</At>
		<At name="Agua rápida" a={2220} b={2235}>
			<Hit word="AGUA" size={620} />
		</At>
		<At name="Piedra rápida" a={2235} b={2250}>
			<Hit word="PIEDRA" size={620} />
		</At>
		<At name="Fuego rápido" a={2250} b={2265}>
			<Hit word="FUEGO" size={620} />
		</At>
		<At name="Aire rápido" a={2265} b={2280}>
			<Hit word="AIRE" size={620} />
		</At>

		<At name="Ir" a={2370} b={2456}>
			<Phrase text="Ir es descubrir." x={960} y={300} size={104} weight={600} />
		</At>
		<At name="Volver" a={2468} b={2572}>
			<Phrase text="Volver es entender." x={960} y={300} size={104} weight={600} />
		</At>
		<At name="Cierre" a={2608} b={2696}>
			<EndTitle />
		</At>
	</AbsoluteFill>
);

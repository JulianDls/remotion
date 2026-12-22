import React from 'react';
import {Composition} from 'remotion';
import {IdaYVuelta} from './IdaYVuelta';

export const Root: React.FC = () => (
	<Composition
		id="IdaYVuelta"
		component={IdaYVuelta}
		width={1920}
		height={1080}
		fps={30}
		durationInFrames={2700}
	/>
);

Create Propagator Prop;
Prop.Type = $tipo;
Prop.FM = FM;
$opciones_gbs
Prop.InitialStepSize = $paso_inicial;
Prop.Accuracy = $accuracy;
Prop.MinStep = $paso_min;
Prop.MaxStep = $paso_max;
Prop.MaxStepAttempts = $intentos_max;
Prop.StopIfAccuracyIsViolated = false;

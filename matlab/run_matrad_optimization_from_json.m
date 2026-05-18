function run_matrad_optimization_from_json(case_dir, optimization_json, output_dir)
%RUN_MATRAD_OPTIMIZATION_FROM_JSON Run matRad example2 photons from Python.
%
% This function is called by Python through:
%
%   matlab -batch "addpath(...); run_matrad_optimization_from_json(case_dir, optimization_json, output_dir);"
%
% Current implementation:
%   1. Reads the LLM optimization JSON for provenance.
%   2. Runs a batch-safe version of matRad_example2_photons.m.
%   3. Avoids GUI and figure calls.
%   4. Exports output_dir/plan_evaluation.json.
%
% Note:
%   The first real bridge intentionally keeps TG119's original cst objectives
%   so that the example runs reliably. Mapping arbitrary LLM objectives into
%   matRad objective classes is the next integration step.

disp('AutoPlan matRad example2 optimization started');

if nargin < 3
    error('run_matrad_optimization_from_json requires case_dir, optimization_json, and output_dir.');
end

if ~exist(output_dir, 'dir')
    mkdir(output_dir);
end

if ~isfile(optimization_json)
    error('optimization_json does not exist: %s', optimization_json);
end

raw_json = fileread(optimization_json);
decoded = jsondecode(raw_json);
if isfield(decoded, 'optimization_settings')
    optimization_settings = decoded.optimization_settings;
else
    optimization_settings = decoded;
end

set(0, 'DefaultFigureVisible', 'off');

matRad_cfg = matRad_rc; %#ok<NASGU>

example_path = which('matRad_example2_photons.m');
if isempty(example_path)
    error('Could not find matRad_example2_photons.m. Check that MATRAD_ROOT was added to the MATLAB path.');
end

example_dir = fileparts(example_path);
tg119_path = fullfile(example_dir, 'TG119.mat');
if ~isfile(tg119_path)
    error('Could not find TG119.mat next to matRad_example2_photons.m: %s', tg119_path);
end

loaded_case = load(tg119_path);
ct = loaded_case.ct;
cst = loaded_case.cst;

pln = build_example2_photon_plan(ct, cst);

disp('Generating example2 steering file...');
stf = matRad_generateStf(ct, cst, pln);

disp('Calculating example2 dose influence matrix...');
dij = matRad_calcDoseInfluence(ct, cst, stf, pln);

disp('Running example2 fluence optimization...');
resultGUI = matRad_fluenceOptimization(dij, cst, pln);

disp('Evaluating example2 optimization result...');
try
    resultGUI.dvh = matRad_calcDVH(cst, resultGUI.physicalDose, 'cum');
    resultGUI.qi = matRad_calcQualityIndicators(cst, pln, resultGUI.physicalDose);
catch analysisError
    warning('AutoPlan:PlanAnalysisFailed', ...
        'Plan analysis failed, exporting basic dose metrics only: %s', analysisError.message);
end

evaluation = evaluate_matrad_plan_to_json(resultGUI, cst, optimization_settings, output_dir, pln);
evaluation.metadata.run = ensure_metadata(case_dir, optimization_json, example_path);
write_json(fullfile(output_dir, 'plan_evaluation.json'), evaluation);

disp('AutoPlan matRad example2 optimization finished');
end

function pln = build_example2_photon_plan(ct, cst)
    pln = struct();
    pln.radiationMode = 'photons';
    pln.machine = 'Generic';
    pln.numOfFractions = 30;
    pln.bioModel = 'none';
    pln.multScen = 'nomScen';

    pln.propStf.gantryAngles = 0:40:359;
    pln.propStf.couchAngles = zeros(1, numel(pln.propStf.gantryAngles));
    pln.propStf.bixelWidth = 5;
    pln.propStf.isoCenter = matRad_getIsoCenter(cst, ct, 0);

    pln.propDoseCalc.doseGrid.resolution.x = 3;
    pln.propDoseCalc.doseGrid.resolution.y = 3;
    pln.propDoseCalc.doseGrid.resolution.z = 3;

    pln.propSeq.runSequencing = 1;
    pln.propOpt.runDAO = 0;
end

function metadata = ensure_metadata(case_dir, optimization_json, example_path)
    metadata = struct();
    metadata.source = 'matRad_example2_photons_batch';
    metadata.case_dir = char(case_dir);
    metadata.optimization_json = char(optimization_json);
    metadata.example_path = char(example_path);
    metadata.llm_objectives_applied_to_cst = false;
    metadata.note = ['TG119 example2 was optimized with its built-in cst objectives. ', ...
        'LLM objective-to-cst class mapping is reserved for the next integration step.'];
end

function write_json(output_path, payload)
    try
        output_text = jsonencode(payload, "PrettyPrint", true);
    catch
        output_text = jsonencode(payload);
    end

    file_id = fopen(output_path, 'w');
    if file_id < 0
        error('Cannot open JSON output for writing: %s', output_path);
    end

    cleanup = onCleanup(@() fclose(file_id));
    fprintf(file_id, '%s\n', output_text);
    clear cleanup;
end

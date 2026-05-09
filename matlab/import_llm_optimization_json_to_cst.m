function cst = import_llm_optimization_json_to_cst(cst, optimization_settings)
%IMPORT_LLM_OPTIMIZATION_JSON_TO_CST Convert LLM objectives into matRad cst.
%
% optimization_settings is expected to contain:
%   optimization_settings.objectives(k).structure
%   optimization_settings.objectives(k).objective_type
%   optimization_settings.objectives(k).target_dose
%   optimization_settings.objectives(k).weight
%
% Structure lookup:
%   matRad cst is commonly a cell array where cst{row,2} stores the structure
%   name and cst{row,6} stores optimization objectives. This helper finds row
%   by comparing objective.structure with cst{row,2}.
%
% Objective writing:
%   This framework records MinDVH, MaxDVH, SquaredDeviation, MeanDose and
%   MaxDose into cst{row,6}. In a production matRad setup, replace the struct
%   placeholders below with the exact matRad objective class constructors used
%   by your matRad version.

    if ~isfield(optimization_settings, 'objectives')
        error('import_llm_optimization_json_to_cst:MissingObjectives', ...
            'optimization_settings.objectives is required.');
    end

    objectives = optimization_settings.objectives;
    if ~isstruct(objectives)
        error('import_llm_optimization_json_to_cst:InvalidObjectives', ...
            'optimization_settings.objectives must decode to a struct array.');
    end

    for k = 1:numel(objectives)
        objective = objectives(k);
        structure_name = char(objective.structure);
        row = find_structure_row(cst, structure_name);

        matrad_objective = build_matrad_objective_placeholder(objective);

        if isempty(cst{row,6})
            cst{row,6} = {};
        end

        if iscell(cst{row,6})
            cst{row,6}{end + 1} = matrad_objective;
        else
            cst{row,6} = {cst{row,6}, matrad_objective};
        end
    end
end

function row = find_structure_row(cst, structure_name)
    row = [];
    for r = 1:size(cst, 1)
        candidate = cst{r,2};
        if isstring(candidate)
            candidate = char(candidate);
        end
        if ischar(candidate) && strcmp(candidate, structure_name)
            row = r;
            return;
        end
    end

    error('import_llm_optimization_json_to_cst:UnknownStructure', ...
        'Structure "%s" was not found in cst(:,2).', structure_name);
end

function matrad_objective = build_matrad_objective_placeholder(objective)
    objective_type = char(objective.objective_type);

    matrad_objective = struct();
    matrad_objective.type = objective_type;
    matrad_objective.weight = objective.weight;
    matrad_objective.dose = objective.target_dose;

    if isfield(objective, 'volume')
        matrad_objective.volume = objective.volume;
    end

    switch objective_type
        case 'MinDVH'
            % TODO: Replace with the matRad MinDVH objective constructor.
            % Usually stores a lower dose-volume target, e.g. D95 >= dose.
            matrad_objective.operator = '>=';

        case 'MaxDVH'
            % TODO: Replace with the matRad MaxDVH objective constructor.
            % Usually stores an upper dose-volume target, e.g. V45 <= volume.
            matrad_objective.operator = '<=';

        case 'SquaredDeviation'
            % TODO: Replace with the matRad SquaredDeviation objective.
            % Typically used for target dose conformity around target_dose.
            matrad_objective.operator = 'around';

        case 'MeanDose'
            % TODO: Replace with the matRad MeanDose objective.
            % Typically used for OAR mean dose reduction.
            matrad_objective.operator = '<=';

        case 'MaxDose'
            % TODO: Replace with the matRad MaxDose objective.
            % Typically used for serial OAR max dose control.
            matrad_objective.operator = '<=';

        otherwise
            error('import_llm_optimization_json_to_cst:UnsupportedObjective', ...
                'Unsupported objective_type "%s".', objective_type);
    end
end

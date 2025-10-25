// // frontend/src/components/MIL217F/BulkFitCalculator.tsx

// import { useState, useEffect } from 'react';
// import {
//     Accordion,
//     Select,
//     Button,
//     Stack,
//     Text,
//     NumberInput,
//     Alert,
//     Table,
//     Badge,
//     LoadingOverlay,
//     Group,
//     Checkbox,
//     Divider,
//     TextInput,
// } from '@mantine/core';
// import { useForm } from '@mantine/form';
// import { notifications } from '@mantine/notifications';
// import { IconCalculator, IconAlertCircle, IconCheck, IconX, IconInfoCircle } from '@tabler/icons-react';
// import * as mil217fApi from '@/api/mil217f';
// import * as componentsApi from '@/api/components';
// import {
//     ComponentTypeCount,
//     MIL217FStyle,
//     MIL217FStyleDetail,
//     BulkConfigureByTypeRequest,
//     ComponentConfigResult,
// } from '@/types';

// interface BulkFitCalculatorProps {
//     projectId: string;
//     onComponentsUpdated?: () => void;
// }

// export const BulkFitCalculator = ({ projectId, onComponentsUpdated }: BulkFitCalculatorProps) => {
//     const [componentTypeCounts, setComponentTypeCounts] = useState<ComponentTypeCount[]>([]);
//     const [selectedType, setSelectedType] = useState<string | null>(null);
//     const [selectedModel, setSelectedModel] = useState<string | null>(null);
//     const [styles, setStyles] = useState<MIL217FStyle[]>([]);
//     const [selectedStyle, setSelectedStyle] = useState<string | null>(null);
//     const [styleDetail, setStyleDetail] = useState<MIL217FStyleDetail | null>(null);
//     const [loading, setLoading] = useState(false);
//     const [results, setResults] = useState<ComponentConfigResult[]>([]);
//     const [hasProjectConfig, setHasProjectConfig] = useState(false);
//     const [useManualFit, setUseManualFit] = useState(false);
//     const [subcircuitDescription, setSubcircuitDescription] = useState('');

//     // Form for automatic calculation (matching ComponentConfigModal pattern)
//     const autoForm = useForm({
//         initialValues: {
//             operating_temperature: 25,
//             operating_power: 0,
//             rated_power: 0,
//             operating_voltage: 0,
//             rated_voltage: 0,
//             quality: '',
//             junction_temp: 0,
//             hotspot_temp: 0,
//         },
//     });

//     // Form for manual FIT input
//     const manualForm = useForm({
//         initialValues: {
//             manual_fit: 0,
//         },
//         validate: {
//             manual_fit: (value) => (value > 0 ? null : 'FIT rate must be greater than 0'),
//         },
//     });

//     /**
//      * Load component type counts on mount
//      */
//     useEffect(() => {
//         const fetchCounts = async () => {
//             try {
//                 const data = await mil217fApi.getComponentTypeCounts(projectId);
//                 setComponentTypeCounts(data.counts);

//                 // Check if project config exists
//                 try {
//                     await mil217fApi.getMil217fConfig(projectId);
//                     setHasProjectConfig(true);
//                 } catch (error: any) {
//                     if (error.status_code === 404) {
//                         setHasProjectConfig(false);
//                     }
//                 }
//             } catch (error: any) {
//                 notifications.show({
//                     title: 'Error',
//                     message: error.detail || 'Failed to load component types',
//                     color: 'red',
//                 });
//             }
//         };

//         fetchCounts();
//     }, [projectId]);

//     /**
//      * Load styles when component type changes
//      */
//     useEffect(() => {
//         if (!selectedType) {
//             setStyles([]);
//             setSelectedStyle(null);
//             setStyleDetail(null);
//             return;
//         }

//         const fetchStyles = async () => {
//             try {
//                 const data = await mil217fApi.getStyles(selectedType);
//                 setStyles(data.styles);

//                 // If no styles available for this type, automatically switch to manual mode
//                 if (data.styles.length === 0 && !useManualFit) {
//                     setUseManualFit(true);
//                 }
//             } catch (error: any) {
//                 notifications.show({
//                     title: 'Error',
//                     message: error.detail || 'Failed to load styles',
//                     color: 'red',
//                 });
//             }
//         };

//         fetchStyles();
//     }, [selectedType]);

//     /**
//      * Load style details when style changes
//      */
//     useEffect(() => {
//         if (!selectedStyle) {
//             setStyleDetail(null);
//             return;
//         }

//         const fetchStyleDetail = async () => {
//             try {
//                 const data = await mil217fApi.getStyleDetail(selectedStyle);
//                 setStyleDetail(data);
//             } catch (error: any) {
//                 notifications.show({
//                     title: 'Error',
//                     message: error.detail || 'Failed to load style details',
//                     color: 'red',
//                 });
//             }
//         };
//         fetchStyleDetail();
//     }, [selectedStyle]);

//     /**
//      * Handle automatic calculation submission
//      */
//     const handleAutoCalculate = async () => {
//         if (!selectedType || !selectedStyle) {
//             notifications.show({
//                 title: 'Error',
//                 message: 'Please select component type and style',
//                 color: 'red',
//             });
//             return;
//         }

//         const requestData: BulkConfigureByTypeRequest = {
//             component_type: selectedType,
//             style_code: selectedStyle,
//             ...autoForm.values,
//         };

//         setLoading(true);
//         try {
//             const response = await mil217fApi.bulkConfigureByType(projectId, requestData);
//             setResults(response.results);

//             if (response.configured_successfully > 0) {
//                 notifications.show({
//                     title: 'Bulk Configuration Complete',
//                     message: `Successfully configured ${response.configured_successfully} of ${response.total_components} components`,
//                     color: response.failed > 0 ? 'yellow' : 'green',
//                 });
//             }

//             if (response.failed > 0) {
//                 notifications.show({
//                     title: 'Some Configurations Failed',
//                     message: `${response.failed} component(s) could not be configured. See details below.`,
//                     color: 'orange',
//                 });
//             }

//             onComponentsUpdated?.();
//         } catch (error: any) {
//             notifications.show({
//                 title: 'Error',
//                 message: error.detail || 'Failed to configure components',
//                 color: 'red',
//             });
//         } finally {
//             setLoading(false);
//         }
//     };

//     /**
//      * Handle manual FIT submission
//      * 
//      * For subcircuits: Uses model-based endpoint to update all subcircuits with the same model
//      * For other components: Uses type-based endpoint to update all components of that type
//      */
//     const handleManualFit = async (values: any) => {
//         if (!selectedType) {
//             notifications.show({
//                 title: 'Error',
//                 message: 'Please select a component type',
//                 color: 'red',
//             });
//             return;
//         }

//         setLoading(true);
//         try {
//             // Handle subcircuit description if applicable
//             if (selectedType === 'subcircuit' && selectedModel && subcircuitDescription.trim()) {
//                 try {
//                     await componentsApi.updateSubcircuitDescription(
//                         projectId,
//                         selectedModel,
//                         subcircuitDescription.trim()
//                     );

//                     notifications.show({
//                         title: 'Description Saved',
//                         message: `Description applied to all ${selectedModel} subcircuits`,
//                         color: 'blue',
//                     });
//                 } catch (error: any) {
//                     console.error('Failed to update subcircuit description:', error);
//                     notifications.show({
//                         title: 'Warning',
//                         message: 'Failed to save description, but will continue with FIT update',
//                         color: 'yellow',
//                     });
//                 }
//             }

//             // Apply FIT rate based on component type
//             if (selectedType === 'subcircuit' && selectedModel) {
//                 // Use model-based endpoint for subcircuits
//                 const response = await componentsApi.updateSubcircuitFitRate(
//                     projectId,
//                     selectedModel,
//                     values.manual_fit
//                 );

//                 if (response.success) {
//                     notifications.show({
//                         title: 'Manual FIT Applied',
//                         message: `Successfully applied FIT to ${response.updated_count} subcircuit${response.updated_count !== 1 ? 's' : ''} with model ${selectedModel}`,
//                         color: response.failed_count > 0 ? 'yellow' : 'green',
//                     });

//                     if (response.failed_count > 0) {
//                         notifications.show({
//                             title: 'Some Updates Failed',
//                             message: `${response.failed_count} subcircuit(s) could not be updated`,
//                             color: 'orange',
//                         });
//                     }
//                 }

//                 setResults([]);

//             } else {
//                 // Use type-based bulk endpoint for non-subcircuits (existing logic)
//                 const response = await mil217fApi.bulkSetManualFit(
//                     projectId,
//                     selectedType,
//                     values.manual_fit
//                 );
//                 setResults(response.results);

//                 if (response.configured_successfully > 0) {
//                     notifications.show({
//                         title: 'Manual FIT Applied',
//                         message: `Successfully applied manual FIT to ${response.configured_successfully} of ${response.total_components} components`,
//                         color: response.failed > 0 ? 'yellow' : 'green',
//                     });
//                 }

//                 if (response.failed > 0) {
//                     notifications.show({
//                         title: 'Some Configurations Failed',
//                         message: `${response.failed} component(s) could not be configured. See details below.`,
//                         color: 'orange',
//                     });
//                 }
//             }

//             onComponentsUpdated?.();
//         } catch (error: any) {
//             notifications.show({
//                 title: 'Error',
//                 message: error.detail || 'Failed to apply manual FIT',
//                 color: 'red',
//             });
//         } finally {
//             setLoading(false);
//         }
//     };

//     /**
//      * Render dynamic form fields for automatic calculation
//      */
//     const renderDynamicFormFields = () => {
//         if (!styleDetail?.required_user_inputs) return null;

//         return styleDetail.required_user_inputs
//             .filter((input) => {
//                 // Filter out fields we don't need in bulk calculator
//                 if (input.name === 'resistance_value') return false;
//                 if (input.name === 'capacitance_value') return false;
//                 if (input.name === 'inductance_value') return false;
//                 if (input.name === 'environment') return false;
//                 return true;
//             })
//             .map((input) => {
//                 // Handle quality dropdown
//                 if (input.name === 'quality' && styleDetail.quality_grades) {
//                     return (
//                         <Select
//                             key={input.name}
//                             label={`${input.symbol || input.name} - ${input.description || ''}`}
//                             description={input.unit ? `Unit: ${input.unit}` : undefined}
//                             data={styleDetail.quality_grades.map((grade) => {
//                                 if (typeof grade === 'string') {
//                                     return { value: grade, label: grade };
//                                 }
//                                 return {
//                                     value: grade.code,
//                                     label: `${grade.code} - ${grade.description}`,
//                                 };
//                             })}
//                             required={input.required}
//                             {...autoForm.getInputProps(input.name)}
//                         />
//                     );
//                 }

//                 // Number input
//                 return (
//                     <NumberInput
//                         key={input.name}
//                         label={`${input.symbol || input.name} - ${input.description || ''}`}
//                         description={input.unit ? `Unit: ${input.unit}` : undefined}
//                         placeholder="0"
//                         required={input.required}
//                         {...autoForm.getInputProps(input.name)}
//                     />
//                 );
//             });
//     };

//     /**
//      * Render results table
//      */
//     const renderResults = () => {
//         if (results.length === 0) return null;

//         const successResults = results.filter((r) => r.success);
//         const failedResults = results.filter((r) => !r.success);

//         return (
//             <Stack gap="md" mt="xl">
//                 <Text size="sm" fw={600}>
//                     Configuration Results
//                 </Text>

//                 <Group gap="xs">
//                     <Badge color="green" variant="light" leftSection={<IconCheck size={14} />}>
//                         {successResults.length} Successful
//                     </Badge>
//                     {failedResults.length > 0 && (
//                         <Badge color="red" variant="light" leftSection={<IconX size={14} />}>
//                             {failedResults.length} Failed
//                         </Badge>
//                     )}
//                 </Group>

//                 <Table striped highlightOnHover>
//                     <Table.Thead>
//                         <Table.Tr>
//                             <Table.Th>Component</Table.Th>
//                             <Table.Th>Status</Table.Th>
//                             <Table.Th>FIT Rate</Table.Th>
//                             <Table.Th>Details</Table.Th>
//                         </Table.Tr>
//                     </Table.Thead>
//                     <Table.Tbody>
//                         {results.map((result) => (
//                             <Table.Tr key={result.component_id}>
//                                 <Table.Td>{result.component_name}</Table.Td>
//                                 <Table.Td>
//                                     {result.success ? (
//                                         <Badge color="green" size="sm">
//                                             Success
//                                         </Badge>
//                                     ) : (
//                                         <Badge color="red" size="sm">
//                                             Failed
//                                         </Badge>
//                                     )}
//                                 </Table.Td>
//                                 <Table.Td>
//                                     {result.success && result.fit_rate !== null
//                                         ? result.fit_rate.toFixed(6)
//                                         : '—'}
//                                 </Table.Td>
//                                 <Table.Td>
//                                     {result.success ? (
//                                         <Text size="xs" c="dimmed">
//                                             {result.source}
//                                         </Text>
//                                     ) : (
//                                         <Text size="xs" c="red">
//                                             {result.error}
//                                         </Text>
//                                     )}
//                                 </Table.Td>
//                             </Table.Tr>
//                         ))}
//                     </Table.Tbody>
//                 </Table>
//             </Stack>
//         );
//     };

//     // Get the selected item details
//     const selectedItem = componentTypeCounts.find(
//         (item) => item.type === selectedType && item.model === selectedModel
//     );
//     const selectedTypeCount = selectedItem?.count || 0;
//     const isSubcircuit = selectedType === 'subcircuit';

//     return (
//         <Accordion.Item value="bulk-calculator">
//             <Accordion.Control icon={<IconCalculator size={20} />}>
//                 Component Subtype - Bulk FIT Calculator
//             </Accordion.Control>
//             <Accordion.Panel>
//                 <Stack gap="md" pos="relative">
//                     <LoadingOverlay visible={loading} />

//                     {!hasProjectConfig && (
//                         <Alert icon={<IconAlertCircle size={16} />} color="orange" variant="light">
//                             <Text size="sm" fw={600} mb={4}>
//                                 Project Configuration Required
//                             </Text>
//                             <Text size="sm">
//                                 Please configure the Project Settings (environment and quality) in the
//                                 accordion above before using the Bulk FIT Calculator.
//                             </Text>
//                         </Alert>
//                     )}

//                     {hasProjectConfig && (
//                         <Alert icon={<IconAlertCircle size={16} />} color="blue" variant="light">
//                             Configure all components of the same type at once. Individual component
//                             configurations can still be overridden manually, but will be replaced if you run
//                             another bulk calculation for that type.
//                         </Alert>
//                     )}

//                     {/* Component Type Selection */}
//                     <Select
//                         label="Select Component Type"
//                         placeholder="Choose a component type"
//                         description="Component types ordered by frequency in your project"
//                         data={componentTypeCounts.map((item) => ({
//                             value: JSON.stringify({ type: item.type, model: item.model, description: item.description }),
//                             label: item.display,
//                         }))}
//                         value={selectedType && selectedModel !== undefined ? JSON.stringify({ type: selectedType, model: selectedModel, description: subcircuitDescription }) : null}
//                         onChange={(value) => {
//                             if (value) {
//                                 const parsed = JSON.parse(value);
//                                 setSelectedType(parsed.type);
//                                 setSelectedModel(parsed.model || null);

//                                 // Pre-populate subcircuit description if it exists
//                                 if (parsed.type === 'subcircuit' && parsed.description) {
//                                     setSubcircuitDescription(parsed.description);
//                                 } else {
//                                     setSubcircuitDescription('');
//                                 }
//                             } else {
//                                 setSelectedType(null);
//                                 setSelectedModel(null);
//                                 setSubcircuitDescription('');
//                             }
//                             setResults([]);
//                             setUseManualFit(false);
//                         }}
//                         clearable
//                         disabled={!hasProjectConfig}
//                     />

//                     {/* Show warning if no styles available */}
//                     {selectedType && styles.length === 0 && (
//                         <Alert icon={<IconAlertCircle size={16} />} color="yellow" variant="light">
//                             <Text size="sm" fw={600} mb={4}>
//                                 No Automatic Calculation Available
//                             </Text>
//                             <Text size="sm">
//                                 This component type (<strong>{selectedType}</strong>) does not have
//                                 automatic FIT calculation support. Please use manual FIT entry below.
//                             </Text>
//                         </Alert>
//                     )}

//                     {/* Manual/Auto Toggle - Only show if type is selected */}
//                     {selectedType && (
//                         <>
//                             <Divider />
//                             <Checkbox
//                                 label={`Use manual FIT rate instead of automatic calculation (applies to ${selectedTypeCount} component${selectedTypeCount !== 1 ? 's' : ''})`}
//                                 checked={useManualFit}
//                                 onChange={(e) => setUseManualFit(e.currentTarget.checked)}
//                                 disabled={styles.length === 0}
//                             />
//                         </>
//                     )}

//                     {/* Manual FIT Form */}
//                     {selectedType && useManualFit && (
//                         <form onSubmit={manualForm.onSubmit(handleManualFit)}>
//                             <Stack gap="md">
//                                 <Alert icon={<IconAlertCircle size={16} />} color="blue" variant="light">
//                                     <Text size="sm">
//                                         {isSubcircuit && selectedModel ? (
//                                             <>
//                                                 This will apply the same manual FIT rate to all{' '}
//                                                 <strong>{selectedTypeCount}</strong> subcircuit{selectedTypeCount !== 1 ? 's' : ''} with model{' '}
//                                                 <strong>{selectedModel}</strong>.
//                                             </>
//                                         ) : (
//                                             <>
//                                                 This will apply the same manual FIT rate to all{' '}
//                                                 <strong>{selectedTypeCount}</strong> component{selectedTypeCount !== 1 ? 's' : ''}.
//                                             </>
//                                         )}
//                                     </Text>
//                                 </Alert>
//                                 {/* Subcircuit Description Field */}
//                                 {isSubcircuit && selectedModel && (
//                                     <>
//                                         <Alert icon={<IconInfoCircle size={16} />} color="blue" variant="light">
//                                             <Text size="sm">
//                                                 Subcircuit Model: <strong>{selectedModel}</strong>
//                                             </Text>
//                                             <Text size="sm" mt={4}>
//                                                 The description you provide will apply to all subcircuits with this model.
//                                             </Text>
//                                         </Alert>

//                                         <TextInput
//                                             label="Subcircuit Description"
//                                             description={`Describe what this ${selectedModel} subcircuit represents`}
//                                             required
//                                             placeholder="e.g., Operational Amplifier - TL081"
//                                             value={subcircuitDescription}
//                                             onChange={(e) => setSubcircuitDescription(e.currentTarget.value)}
//                                         />

//                                         <Divider />
//                                     </>
//                                 )}

//                                 <NumberInput
//                                     label="Manual FIT Rate"
//                                     description="Failures in Time (failures per 1 billion hours)"
//                                     placeholder="0.00001"
//                                     required
//                                     min={0}
//                                     step={0.000001}
//                                     decimalScale={8}
//                                     {...manualForm.getInputProps('manual_fit')}
//                                 />

//                                 <Button
//                                     type="submit"
//                                     leftSection={<IconCalculator size={16} />}
//                                     disabled={loading}
//                                     fullWidth
//                                 >
//                                     Apply Manual FIT to All {selectedTypeCount} Component{selectedTypeCount !== 1 ? 's' : ''}
//                                 </Button>
//                             </Stack>
//                         </form>
//                     )}

//                     {/* Automatic Calculation Form */}
//                     {selectedType && !useManualFit && styles.length > 0 && (
//                         <>
//                             <Select
//                                 label="Select Style/Subtype"
//                                 placeholder="Choose a style"
//                                 description="MIL-217F style to apply to all components"
//                                 data={styles.map((style) => ({
//                                     value: style.style_code,
//                                     label: `${style.style_code} - ${style.description}`,
//                                 }))}
//                                 value={selectedStyle}
//                                 onChange={(value) => {
//                                     setSelectedStyle(value);
//                                     setResults([]);
//                                 }}
//                                 searchable
//                                 clearable
//                             />

//                             {/* Dynamic form fields */}
//                             {selectedStyle && styleDetail && (
//                                 <>
//                                     <Text size="sm" fw={600} mt="md">
//                                         Configuration Parameters
//                                     </Text>
//                                     {renderDynamicFormFields()}

//                                     <Button
//                                         leftSection={<IconCalculator size={16} />}
//                                         onClick={handleAutoCalculate}
//                                         disabled={loading}
//                                         mt="md"
//                                         fullWidth
//                                     >
//                                         Calculate FIT for All {selectedTypeCount} Component{selectedTypeCount !== 1 ? 's' : ''}
//                                     </Button>
//                                 </>
//                             )}
//                         </>
//                     )}

//                     {/* Results */}
//                     {renderResults()}
//                 </Stack>
//             </Accordion.Panel>
//         </Accordion.Item>
//     );
// };


// frontend/src/components/MIL217F/BulkFitCalculator.tsx

import { useState, useEffect } from 'react';
import {
    Select,
    Button,
    Stack,
    Text,
    NumberInput,
    Alert,
    Table,
    Badge,
    LoadingOverlay,
    Group,
    Checkbox,
    Divider,
    TextInput,
} from '@mantine/core';
import { useForm } from '@mantine/form';
import { notifications } from '@mantine/notifications';
import { IconCalculator, IconAlertCircle, IconCheck, IconX, IconInfoCircle } from '@tabler/icons-react';
import * as mil217fApi from '@/api/mil217f';
import * as componentsApi from '@/api/components';
import {
    ComponentTypeCount,
    MIL217FStyle,
    MIL217FStyleDetail,
    BulkConfigureByTypeRequest,
    ComponentConfigResult,
} from '@/types';

interface BulkFitCalculatorProps {
    projectId: string;
    onComponentsUpdated?: () => void;
}

export const BulkFitCalculator = ({ projectId, onComponentsUpdated }: BulkFitCalculatorProps) => {
    const [componentTypeCounts, setComponentTypeCounts] = useState<ComponentTypeCount[]>([]);
    const [selectedType, setSelectedType] = useState<string | null>(null);
    const [selectedModel, setSelectedModel] = useState<string | null>(null);
    const [styles, setStyles] = useState<MIL217FStyle[]>([]);
    const [selectedStyle, setSelectedStyle] = useState<string | null>(null);
    const [styleDetail, setStyleDetail] = useState<MIL217FStyleDetail | null>(null);
    const [loading, setLoading] = useState(false);
    const [results, setResults] = useState<ComponentConfigResult[]>([]);
    const [hasProjectConfig, setHasProjectConfig] = useState(false);
    const [useManualFit, setUseManualFit] = useState(false);
    const [subcircuitDescription, setSubcircuitDescription] = useState('');

    // Form for automatic calculation (matching ComponentConfigModal pattern)
    const autoForm = useForm({
        initialValues: {
            operating_temperature: 25,
            operating_power: 0,
            rated_power: 0,
            operating_voltage: 0,
            rated_voltage: 0,
            quality: '',
            junction_temp: 0,
            hotspot_temp: 0,
        },
    });

    // Form for manual FIT input
    const manualForm = useForm({
        initialValues: {
            manual_fit: 0,
        },
        validate: {
            manual_fit: (value) => (value > 0 ? null : 'FIT rate must be greater than 0'),
        },
    });

    /**
     * Load component type counts on mount
     */
    useEffect(() => {
        const fetchCounts = async () => {
            try {
                const data = await mil217fApi.getComponentTypeCounts(projectId);
                setComponentTypeCounts(data.counts);

                // Check if project config exists
                try {
                    await mil217fApi.getMil217fConfig(projectId);
                    setHasProjectConfig(true);
                } catch (error: any) {
                    if (error.status_code === 404) {
                        setHasProjectConfig(false);
                    }
                }
            } catch (error: any) {
                notifications.show({
                    title: 'Error',
                    message: error.detail || 'Failed to load component types',
                    color: 'red',
                });
            }
        };

        fetchCounts();
    }, [projectId]);

    /**
     * Load styles when component type changes
     */
    useEffect(() => {
        if (!selectedType) {
            setStyles([]);
            setSelectedStyle(null);
            setStyleDetail(null);
            return;
        }

        const fetchStyles = async () => {
            try {
                const data = await mil217fApi.getStyles(selectedType);
                setStyles(data.styles);

                // If no styles available for this type, automatically switch to manual mode
                if (data.styles.length === 0 && !useManualFit) {
                    setUseManualFit(true);
                }
            } catch (error: any) {
                notifications.show({
                    title: 'Error',
                    message: error.detail || 'Failed to load styles',
                    color: 'red',
                });
            }
        };

        fetchStyles();
    }, [selectedType]);

    /**
     * Load style details when style changes
     */
    useEffect(() => {
        if (!selectedStyle) {
            setStyleDetail(null);
            return;
        }

        const fetchStyleDetail = async () => {
            try {
                const data = await mil217fApi.getStyleDetail(selectedStyle);
                setStyleDetail(data);
            } catch (error: any) {
                notifications.show({
                    title: 'Error',
                    message: error.detail || 'Failed to load style details',
                    color: 'red',
                });
            }
        };
        fetchStyleDetail();
    }, [selectedStyle]);

    /**
     * Handle automatic calculation submission
     */
    const handleAutoCalculate = async () => {
        if (!selectedType || !selectedStyle) {
            notifications.show({
                title: 'Error',
                message: 'Please select component type and style',
                color: 'red',
            });
            return;
        }

        const requestData: BulkConfigureByTypeRequest = {
            component_type: selectedType,
            style_code: selectedStyle,
            ...autoForm.values,
        };

        setLoading(true);
        try {
            const response = await mil217fApi.bulkConfigureByType(projectId, requestData);
            setResults(response.results);

            if (response.configured_successfully > 0) {
                notifications.show({
                    title: 'Bulk Configuration Complete',
                    message: `Successfully configured ${response.configured_successfully} of ${response.total_components} components`,
                    color: response.failed > 0 ? 'yellow' : 'green',
                });
            }

            if (response.failed > 0) {
                notifications.show({
                    title: 'Some Configurations Failed',
                    message: `${response.failed} component(s) could not be configured. See details below.`,
                    color: 'orange',
                });
            }

            onComponentsUpdated?.();
        } catch (error: any) {
            notifications.show({
                title: 'Error',
                message: error.detail || 'Failed to configure components',
                color: 'red',
            });
        } finally {
            setLoading(false);
        }
    };

    /**
     * Handle manual FIT submission
     */
    const handleManualFit = async (values: any) => {
        if (!selectedType) {
            notifications.show({
                title: 'Error',
                message: 'Please select a component type',
                color: 'red',
            });
            return;
        }

        setLoading(true);
        try {
            // Handle subcircuit description if applicable
            if (selectedType === 'subcircuit' && selectedModel && subcircuitDescription.trim()) {
                try {
                    await componentsApi.updateSubcircuitDescription(
                        projectId,
                        selectedModel,
                        subcircuitDescription.trim()
                    );

                    notifications.show({
                        title: 'Description Saved',
                        message: `Description applied to all ${selectedModel} subcircuits`,
                        color: 'blue',
                    });
                } catch (error: any) {
                    console.error('Failed to update subcircuit description:', error);
                    notifications.show({
                        title: 'Warning',
                        message: 'Failed to save description, but will continue with FIT update',
                        color: 'yellow',
                    });
                }
            }

            // Apply FIT rate based on component type
            if (selectedType === 'subcircuit' && selectedModel) {
                // Use model-based endpoint for subcircuits
                const response = await componentsApi.updateSubcircuitFitRate(
                    projectId,
                    selectedModel,
                    values.manual_fit
                );

                if (response.success) {
                    notifications.show({
                        title: 'Manual FIT Applied',
                        message: `Successfully applied FIT to ${response.updated_count} subcircuit${response.updated_count !== 1 ? 's' : ''} with model ${selectedModel}`,
                        color: response.failed_count > 0 ? 'yellow' : 'green',
                    });

                    if (response.failed_count > 0) {
                        notifications.show({
                            title: 'Some Updates Failed',
                            message: `${response.failed_count} subcircuit(s) could not be updated`,
                            color: 'orange',
                        });
                    }
                }

                setResults([]);

            } else {
                // Use type-based bulk endpoint for non-subcircuits (existing logic)
                const response = await mil217fApi.bulkSetManualFit(
                    projectId,
                    selectedType,
                    values.manual_fit
                );
                setResults(response.results);

                if (response.configured_successfully > 0) {
                    notifications.show({
                        title: 'Manual FIT Applied',
                        message: `Successfully applied manual FIT to ${response.configured_successfully} of ${response.total_components} components`,
                        color: response.failed > 0 ? 'yellow' : 'green',
                    });
                }

                if (response.failed > 0) {
                    notifications.show({
                        title: 'Some Configurations Failed',
                        message: `${response.failed} component(s) could not be configured. See details below.`,
                        color: 'orange',
                    });
                }
            }

            onComponentsUpdated?.();
        } catch (error: any) {
            notifications.show({
                title: 'Error',
                message: error.detail || 'Failed to apply manual FIT',
                color: 'red',
            });
        } finally {
            setLoading(false);
        }
    };

    /**
     * Render dynamic form fields for automatic calculation
     */
    const renderDynamicFormFields = () => {
        if (!styleDetail?.required_user_inputs) return null;

        return styleDetail.required_user_inputs
            .filter((input) => {
                // Filter out fields we don't need in bulk calculator
                if (input.name === 'resistance_value') return false;
                if (input.name === 'capacitance_value') return false;
                if (input.name === 'inductance_value') return false;
                if (input.name === 'environment') return false;
                return true;
            })
            .map((input) => {
                // Handle quality dropdown
                if (input.name === 'quality' && styleDetail.quality_grades) {
                    return (
                        <Select
                            key={input.name}
                            label={`${input.symbol || input.name} - ${input.description || ''}`}
                            description={input.unit ? `Unit: ${input.unit}` : undefined}
                            data={styleDetail.quality_grades.map((grade) => {
                                if (typeof grade === 'string') {
                                    return { value: grade, label: grade };
                                }
                                return {
                                    value: grade.code,
                                    label: `${grade.code} - ${grade.description}`,
                                };
                            })}
                            required={input.required}
                            {...autoForm.getInputProps(input.name)}
                        />
                    );
                }

                // Number input
                return (
                    <NumberInput
                        key={input.name}
                        label={`${input.symbol || input.name} - ${input.description || ''}`}
                        description={input.unit ? `Unit: ${input.unit}` : undefined}
                        placeholder="0"
                        required={input.required}
                        {...autoForm.getInputProps(input.name)}
                    />
                );
            });
    };

    /**
     * Render results table
     */
    const renderResults = () => {
        if (results.length === 0) return null;

        const successResults = results.filter((r) => r.success);
        const failedResults = results.filter((r) => !r.success);

        return (
            <Stack gap="md" mt="xl">
                <Text size="sm" fw={600}>
                    Configuration Results
                </Text>

                <Group gap="xs">
                    <Badge color="green" variant="light" leftSection={<IconCheck size={14} />}>
                        {successResults.length} Successful
                    </Badge>
                    {failedResults.length > 0 && (
                        <Badge color="red" variant="light" leftSection={<IconX size={14} />}>
                            {failedResults.length} Failed
                        </Badge>
                    )}
                </Group>

                <Table striped highlightOnHover>
                    <Table.Thead>
                        <Table.Tr>
                            <Table.Th>Component</Table.Th>
                            <Table.Th>Status</Table.Th>
                            <Table.Th>FIT Rate</Table.Th>
                            <Table.Th>Details</Table.Th>
                        </Table.Tr>
                    </Table.Thead>
                    <Table.Tbody>
                        {results.map((result) => (
                            <Table.Tr key={result.component_id}>
                                <Table.Td>{result.component_name}</Table.Td>
                                <Table.Td>
                                    {result.success ? (
                                        <Badge color="green" size="sm">
                                            Success
                                        </Badge>
                                    ) : (
                                        <Badge color="red" size="sm">
                                            Failed
                                        </Badge>
                                    )}
                                </Table.Td>
                                <Table.Td>
                                    {result.success && result.fit_rate !== null
                                        ? result.fit_rate.toFixed(6)
                                        : '—'}
                                </Table.Td>
                                <Table.Td>
                                    {result.success ? (
                                        <Text size="xs" c="dimmed">
                                            {result.source}
                                        </Text>
                                    ) : (
                                        <Text size="xs" c="red">
                                            {result.error}
                                        </Text>
                                    )}
                                </Table.Td>
                            </Table.Tr>
                        ))}
                    </Table.Tbody>
                </Table>
            </Stack>
        );
    };

    // Get the selected item details
    const selectedItem = componentTypeCounts.find(
        (item) => item.type === selectedType && item.model === selectedModel
    );
    const selectedTypeCount = selectedItem?.count || 0;
    const isSubcircuit = selectedType === 'subcircuit';

    return (
        <Stack gap="md" pos="relative">
            <LoadingOverlay visible={loading} />

            {!hasProjectConfig && (
                <Alert icon={<IconAlertCircle size={16} />} color="orange" variant="light">
                    <Text size="sm" fw={600} mb={4}>
                        Project Configuration Required
                    </Text>
                    <Text size="sm">
                        Please configure the Project Settings (environment and quality) in the
                        accordion above before using the Bulk FIT Calculator.
                    </Text>
                </Alert>
            )}

            {hasProjectConfig && (
                <Alert icon={<IconAlertCircle size={16} />} color="blue" variant="light">
                    Configure all components of the same type at once. Individual component
                    configurations can still be overridden manually, but will be replaced if you run
                    another bulk calculation for that type.
                </Alert>
            )}

            {/* Component Type Selection */}
            <Select
                label="Select Component Type"
                placeholder="Choose a component type"
                description="Component types ordered by frequency in your project"
                data={componentTypeCounts.map((item) => ({
                    value: JSON.stringify({ type: item.type, model: item.model, description: item.description }),
                    label: item.display,
                }))}
                value={selectedType && selectedModel !== undefined ? JSON.stringify({ type: selectedType, model: selectedModel, description: subcircuitDescription }) : null}
                onChange={(value) => {
                    if (value) {
                        const parsed = JSON.parse(value);
                        setSelectedType(parsed.type);
                        setSelectedModel(parsed.model || null);

                        // Pre-populate subcircuit description if it exists
                        if (parsed.type === 'subcircuit' && parsed.description) {
                            setSubcircuitDescription(parsed.description);
                        } else {
                            setSubcircuitDescription('');
                        }
                    } else {
                        setSelectedType(null);
                        setSelectedModel(null);
                        setSubcircuitDescription('');
                    }
                    setResults([]);
                    setUseManualFit(false);
                }}
                clearable
                disabled={!hasProjectConfig}
            />

            {/* Show warning if no styles available */}
            {selectedType && styles.length === 0 && (
                <Alert icon={<IconAlertCircle size={16} />} color="yellow" variant="light">
                    <Text size="sm" fw={600} mb={4}>
                        No Automatic Calculation Available
                    </Text>
                    <Text size="sm">
                        This component type (<strong>{selectedType}</strong>) does not have
                        automatic FIT calculation support. Please use manual FIT entry below.
                    </Text>
                </Alert>
            )}

            {/* Manual/Auto Toggle - Only show if type is selected */}
            {selectedType && (
                <>
                    <Divider />
                    <Checkbox
                        label={`Use manual FIT rate instead of automatic calculation (applies to ${selectedTypeCount} component${selectedTypeCount !== 1 ? 's' : ''})`}
                        checked={useManualFit}
                        onChange={(event) => {
                            setUseManualFit(event.currentTarget.checked);
                            setResults([]);
                        }}
                    />
                </>
            )}

            {/* Manual FIT Form */}
            {useManualFit && selectedType && (
                <form onSubmit={manualForm.onSubmit(handleManualFit)}>
                    <Stack gap="md">
                        {isSubcircuit && (
                            <>
                                <Alert icon={<IconInfoCircle size={16} />} color="blue" variant="light">
                                    <Text size="sm">
                                        This will apply the same FIT rate and description to all <strong>{selectedModel}</strong> subcircuits in your project.
                                    </Text>
                                </Alert>

                                <TextInput
                                    label="Subcircuit Description"
                                    description={`Describe what this ${selectedModel} subcircuit represents`}
                                    required
                                    placeholder="e.g., Operational Amplifier - TL081"
                                    value={subcircuitDescription}
                                    onChange={(e) => setSubcircuitDescription(e.currentTarget.value)}
                                />

                                <Divider />
                            </>
                        )}

                        <NumberInput
                            label="Manual FIT Rate"
                            description="Failures in Time (failures per 1 billion hours)"
                            placeholder="0.00001"
                            required
                            min={0}
                            step={0.000001}
                            decimalScale={8}
                            {...manualForm.getInputProps('manual_fit')}
                        />

                        <Button
                            type="submit"
                            leftSection={<IconCalculator size={16} />}
                            disabled={loading}
                            fullWidth
                        >
                            Apply Manual FIT to All {selectedTypeCount} Component{selectedTypeCount !== 1 ? 's' : ''}
                        </Button>
                    </Stack>
                </form>
            )}

            {/* Automatic Calculation Form */}
            {selectedType && !useManualFit && styles.length > 0 && (
                <>
                    <Select
                        label="Select Style/Subtype"
                        placeholder="Choose a style"
                        description="MIL-217F style to apply to all components"
                        data={styles.map((style) => ({
                            value: style.style_code,
                            label: `${style.style_code} - ${style.description}`,
                        }))}
                        value={selectedStyle}
                        onChange={(value) => {
                            setSelectedStyle(value);
                            setResults([]);
                        }}
                        searchable
                        clearable
                    />

                    {/* Dynamic form fields */}
                    {selectedStyle && styleDetail && (
                        <>
                            <Text size="sm" fw={600} mt="md">
                                Configuration Parameters
                            </Text>
                            {renderDynamicFormFields()}

                            <Button
                                leftSection={<IconCalculator size={16} />}
                                onClick={handleAutoCalculate}
                                disabled={loading}
                                mt="md"
                                fullWidth
                            >
                                Calculate FIT for All {selectedTypeCount} Component{selectedTypeCount !== 1 ? 's' : ''}
                            </Button>
                        </>
                    )}
                </>
            )}

            {/* Results */}
            {renderResults()}
        </Stack>
    );
};
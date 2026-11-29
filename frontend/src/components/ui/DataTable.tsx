import React from 'react';

interface Column<T> {
  header: string;
  accessorKey: keyof T;
  cell?: (item: T) => React.ReactNode;
}

interface DataTableProps<T> {
  data: T[];
  columns: Column<T>[];
  keyExtractor: (item: T) => string;
}

export function DataTable<T>({ data, columns, keyExtractor }: DataTableProps<T>) {
  if (data.length === 0) {
    return (
      <div className="border border-[#EAE2D0] rounded-3xl bg-white p-10 text-center">
        <p className="text-[#B5AF9D] text-sm">No data available.</p>
      </div>
    );
  }

  return (
    <div className="border border-[#EAE2D0] rounded-3xl bg-white overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-[#FAF7EF] text-[#B5AF9D] border-b border-[#EAE2D0]">
            <tr>
              {columns.map((col, idx) => (
                <th key={idx} className="px-6 py-3.5 font-semibold tracking-wider text-xs uppercase">
                  {col.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F2EDE1]">
            {data.map((item) => (
              <tr key={keyExtractor(item)} className="hover:bg-[#FAF7EF] transition-colors">
                {columns.map((col, idx) => (
                  <td key={idx} className="px-6 py-4 whitespace-nowrap text-ink">
                    {col.cell ? col.cell(item) : (item[col.accessorKey] as React.ReactNode)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
